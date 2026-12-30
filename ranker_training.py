import logging
import pickle
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from config import TRAINING_QUERIES_PATH
from evaluation import TEST_CASES, mean_reciprocal_rank
from experiment_tracking import log_training
from feedback_store import Feedback, FeedbackStore
from hybrid_engine import HybridEngine

FEATURE_NAMES = ("cosinus", "bm25", "couverture")

# Un avis réel compte plus qu'un exemple de départ, en partie supposé.
FEEDBACK_WEIGHT = 5.0

logger = logging.getLogger("uvicorn.error")


@dataclass(frozen=True)
class TrainingReport:
    example_count: int
    feedback_count: int
    current_score: float
    new_score: float
    accepted: bool


def load_training_queries(path: Path = TRAINING_QUERIES_PATH) -> dict[str, set[int]]:
    rows = pd.read_csv(path, dtype=str)
    return {
        query: {int(id_) for id_ in ids.split(";")}
        for query, ids in zip(rows["requete"], rows["ids"])
    }


def initial_examples(
    engine: HybridEngine, queries: dict[str, set[int]]
) -> list[Feedback]:
    """Exemples de départ : tout candidat non attendu est supposé inutile."""
    return [
        Feedback(query, document_id, document_id in expected_ids)
        for query, expected_ids in queries.items()
        for document_id in sorted(
            expected_ids | {m.document_id for m in engine.candidates(query)}
        )
    ]


def train_ranker(
    engine: HybridEngine, initial: list[Feedback], feedback: list[Feedback]
) -> Pipeline:
    examples = initial + feedback
    features = np.vstack(
        [engine.features(e.query, [e.document_id]) for e in examples]
    )
    labels = [e.useful for e in examples]
    ranker = make_pipeline(
        StandardScaler(), LogisticRegression(class_weight="balanced")
    )
    weights = [1.0] * len(initial) + [FEEDBACK_WEIGHT] * len(feedback)
    return ranker.fit(features, labels, logisticregression__sample_weight=weights)


class RankerTrainer:
    """Réentraîne le classement et ne garde un modèle que s'il n'est pas moins bon."""

    def __init__(
        self,
        engine: HybridEngine,
        store: FeedbackStore,
        ranker_path: Path,
        queries: dict[str, set[int]],
        evaluation_cases: dict[str, set[int]] = TEST_CASES,
    ) -> None:
        self._engine = engine
        self._store = store
        self._ranker_path = ranker_path
        self._queries = queries
        self._evaluation_cases = evaluation_cases
        self._lock = threading.Lock()

    def load(self) -> bool:
        """Charge le modèle enregistré, s'il existe."""
        if not self._ranker_path.exists():
            return False
        # Fichier écrit par ce programme : ne jamais y placer un .pkl reçu
        # d'ailleurs, car son chargement peut exécuter du code.
        with self._ranker_path.open("rb") as file:
            self._engine.ranker = pickle.load(file)
        return True

    def load_or_train(self) -> None:
        if not self.load():
            self.retrain()

    def retrain(self) -> TrainingReport:
        with self._lock:
            known_feedback = [
                feedback
                for feedback in self._store.all()
                if self._engine.semantic.has_document(feedback.document_id)
            ]
            initial = initial_examples(self._engine, self._queries)
            ranker = train_ranker(self._engine, initial, known_feedback)

            current_score = self._evaluate(self._engine)
            new_score = self._evaluate(self._engine.with_ranker(ranker))
            accepted = new_score >= current_score
            if accepted:
                self._save(ranker)
                self._engine.ranker = ranker

        report = TrainingReport(
            len(initial) + len(known_feedback),
            len(known_feedback),
            current_score,
            new_score,
            accepted,
        )
        logger.info("Entraînement du classement : %s", report)
        self._track(report, ranker)
        return report

    def _track(self, report: TrainingReport, ranker: Pipeline) -> None:
        coefficients = ranker[-1].coef_[0]
        log_training(
            params={
                "poids_avis": FEEDBACK_WEIGHT,
                "exemples": report.example_count,
                "avis": report.feedback_count,
            },
            metrics={
                "score_actuel": report.current_score,
                "score_nouveau": report.new_score,
                "accepte": float(report.accepted),
                **{
                    f"coef_{name}": float(value)
                    for name, value in zip(FEATURE_NAMES, coefficients, strict=True)
                },
            },
            model_path=self._ranker_path if report.accepted else None,
        )

    def _evaluate(self, engine: HybridEngine) -> float:
        return mean_reciprocal_rank(engine, self._evaluation_cases)

    def _save(self, ranker: Pipeline) -> None:
        temporary_path = self._ranker_path.with_suffix(".tmp")
        with temporary_path.open("wb") as file:
            pickle.dump(ranker, file)
        temporary_path.replace(self._ranker_path)
