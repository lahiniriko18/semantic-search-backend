import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, RedirectResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import (
    CORS_ORIGIN_REGEX,
    CORS_ORIGINS,
    DEFAULT_RESULT_COUNT,
    EXPORT_TOKEN,
    FEEDBACK_PATH,
    FEEDBACK_RATE_LIMIT,
    MAX_RESULT_COUNT,
    MONITORED_SEARCHES,
    RANKER_PATH,
    RETRAIN_EVERY,
    SEARCH_LOG_PATH,
    SEARCH_RATE_LIMIT,
)
from dvc_trigger import request_version
from feedback_store import Feedback, FeedbackStore
from hybrid_engine import HybridEngine
from keyword_engine import KeywordEngine
from ranker_training import RankerTrainer, load_training_queries
from rate_limiter import RateLimiter
from schemas import (
    ComparisonResult,
    FeedbackRequest,
    HealthStatus,
    QueryText,
    SearchResult,
)
from search_engine import Match, SearchEngine
from search_log import SearchLog, record_search


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    semantic = SearchEngine.load()
    engine = HybridEngine(semantic, KeywordEngine(semantic.documents))
    store = FeedbackStore(FEEDBACK_PATH)
    trainer = RankerTrainer(engine, store, RANKER_PATH, load_training_queries())
    trainer.load_or_train()

    app.state.engine = engine
    app.state.feedback_store = store
    app.state.trainer = trainer
    app.state.search_log = SearchLog(SEARCH_LOG_PATH)
    yield


app = FastAPI(title="Moteur de recherche sémantique", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

# Une recherche et une comparaison coûtent le même calcul : compteur commun.
search_limiter = RateLimiter(SEARCH_RATE_LIMIT)
feedback_limiter = RateLimiter(FEEDBACK_RATE_LIMIT)


def get_engine(request: Request) -> HybridEngine:
    return request.app.state.engine


def get_feedback_store(request: Request) -> FeedbackStore:
    return request.app.state.feedback_store


def get_trainer(request: Request) -> RankerTrainer:
    return request.app.state.trainer


def get_search_log(request: Request) -> SearchLog:
    return request.app.state.search_log


def check_export_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
) -> None:
    token = credentials.credentials if credentials else ""
    # Durée constante : le temps de réponse ne révèle rien du jeton.
    is_valid = secrets.compare_digest(token.encode(), EXPORT_TOKEN.encode())
    if not EXPORT_TOKEN or not is_valid:
        raise HTTPException(status_code=403, detail="Accès refusé")


Engine = Annotated[HybridEngine, Depends(get_engine)]
SearchQuery = Annotated[QueryText, Query(description="Requête en langage naturel")]
ResultCount = Annotated[int, Query(ge=1, le=MAX_RESULT_COUNT)]


def to_results(matches: list[Match]) -> list[SearchResult]:
    return [
        SearchResult(id=match.document_id, texte=match.texte, score=match.score)
        for match in matches
    ]


@app.get("/search", dependencies=[Depends(search_limiter)])
def search(
    engine: Engine,
    search_log: Annotated[SearchLog, Depends(get_search_log)],
    background_tasks: BackgroundTasks,
    q: SearchQuery,
    k: ResultCount = DEFAULT_RESULT_COUNT,
) -> list[SearchResult]:
    # Après la réponse : la surveillance ne ralentit pas la recherche.
    background_tasks.add_task(record_search, engine, search_log, q)
    return to_results(engine.search(q, k))


@app.get("/compare", dependencies=[Depends(search_limiter)])
def compare(
    engine: Engine, q: SearchQuery, k: ResultCount = DEFAULT_RESULT_COUNT
) -> ComparisonResult:
    return ComparisonResult(
        semantique=to_results(engine.semantic.search(q, k)),
        mots_cles=to_results(engine.keywords.search(q, k)),
    )


# Public : uniquement des chiffres et des dates, jamais le texte des requêtes.
@app.get("/monitoring/searches", dependencies=[Depends(search_limiter)])
def monitored_searches(
    search_log: Annotated[SearchLog, Depends(get_search_log)],
) -> PlainTextResponse:
    return PlainTextResponse(
        search_log.recent(MONITORED_SEARCHES), media_type="text/csv"
    )


@app.post(
    "/feedback", status_code=204, dependencies=[Depends(feedback_limiter)]
)
def add_feedback(
    feedback: FeedbackRequest,
    background_tasks: BackgroundTasks,
    engine: Engine,
    store: Annotated[FeedbackStore, Depends(get_feedback_store)],
    trainer: Annotated[RankerTrainer, Depends(get_trainer)],
) -> None:
    if not engine.semantic.has_document(feedback.id):
        raise HTTPException(status_code=404, detail="Document inconnu")
    count = store.add(Feedback(feedback.q, feedback.id, feedback.utile))
    if count % RETRAIN_EVERY == 0:
        # Exécutées dans cet ordre, après la réponse.
        background_tasks.add_task(trainer.retrain)
        background_tasks.add_task(request_version)


# Pour DVC. Privé : les avis contiennent le texte des requêtes.
@app.get(
    "/feedback/export",
    dependencies=[Depends(feedback_limiter), Depends(check_export_token)],
)
def export_feedback(
    store: Annotated[FeedbackStore, Depends(get_feedback_store)],
) -> Response:
    return Response(
        store.export(), media_type="text/csv", headers={"Cache-Control": "no-store"}
    )


# Le serveur n'accepte les requêtes qu'une fois l'index et le modèle chargés.
# `async` évite d'attendre un thread lorsque des recherches les occupent tous.
@app.get("/health")
async def health() -> HealthStatus:
    return HealthStatus()


@app.get("/", include_in_schema=False)
def home() -> RedirectResponse:
    return RedirectResponse("/docs")
