from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import StringConstraints

from config import (
    CORS_ORIGINS,
    DEFAULT_RESULT_COUNT,
    MAX_QUERY_LENGTH,
    MAX_RESULT_COUNT,
    MIN_QUERY_LENGTH,
)
from keyword_engine import KeywordEngine
from schemas import ComparisonResult, HealthStatus, SearchResult
from search_engine import Match, SearchEngine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.engine = SearchEngine.load()
    app.state.keyword_engine = KeywordEngine(app.state.engine.documents)
    yield


app = FastAPI(title="Moteur de recherche sémantique", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET"],
)


def get_engine(request: Request) -> SearchEngine:
    return request.app.state.engine


def get_keyword_engine(request: Request) -> KeywordEngine:
    return request.app.state.keyword_engine


def to_results(matches: list[Match]) -> list[SearchResult]:
    return [SearchResult(texte=match.texte, score=match.score) for match in matches]


SearchQuery = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=MIN_QUERY_LENGTH,
        max_length=MAX_QUERY_LENGTH,
    ),
    Query(description="Requête en langage naturel"),
]
ResultCount = Annotated[int, Query(ge=1, le=MAX_RESULT_COUNT)]


@app.get("/search")
def search(
    engine: Annotated[SearchEngine, Depends(get_engine)],
    q: SearchQuery,
    k: ResultCount = DEFAULT_RESULT_COUNT,
) -> list[SearchResult]:
    return to_results(engine.search(q, k))


@app.get("/compare")
def compare(
    engine: Annotated[SearchEngine, Depends(get_engine)],
    keyword_engine: Annotated[KeywordEngine, Depends(get_keyword_engine)],
    q: SearchQuery,
    k: ResultCount = DEFAULT_RESULT_COUNT,
) -> ComparisonResult:
    return ComparisonResult(
        semantique=to_results(engine.search(q, k)),
        mots_cles=to_results(keyword_engine.search(q, k)),
    )


# Le serveur n'accepte les requêtes qu'une fois l'index et le modèle chargés.
# `async` évite d'attendre un thread lorsque des recherches les occupent tous.
@app.get("/health")
async def health() -> HealthStatus:
    return HealthStatus()


@app.get("/", include_in_schema=False)
def home() -> RedirectResponse:
    return RedirectResponse("/docs")
