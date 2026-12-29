from collections.abc import Sequence

import numpy as np
from sklearn.pipeline import Pipeline

from keyword_engine import KeywordEngine
from search_engine import Match, SearchEngine

# Nombre de documents proposés par chaque méthode avant le classement appris.
CANDIDATE_COUNT = 20


class HybridEngine:
    """Classe les résultats avec le modèle appris, ou par le sens à défaut."""

    def __init__(
        self,
        semantic: SearchEngine,
        keywords: KeywordEngine,
        ranker: Pipeline | None = None,
    ) -> None:
        self.semantic = semantic
        self.keywords = keywords
        self.ranker = ranker

    def with_ranker(self, ranker: Pipeline) -> "HybridEngine":
        return HybridEngine(self.semantic, self.keywords, ranker)

    def search(self, query: str, k: int) -> list[Match]:
        # Copie locale : un réentraînement peut remplacer le modèle à tout moment.
        ranker = self.ranker
        if ranker is None:
            return self.semantic.search(query, k)

        candidates = self.candidates(query, max(k, CANDIDATE_COUNT))
        features = self.features(query, [match.document_id for match in candidates])
        probabilities = ranker.predict_proba(features)[:, 1]
        ranked = sorted(
            zip(candidates, probabilities), key=lambda item: item[1], reverse=True
        )
        return [
            Match(match.document_id, match.texte, round(float(probability), 3))
            for match, probability in ranked[:k]
        ]

    def candidates(self, query: str, count: int = CANDIDATE_COUNT) -> list[Match]:
        matches = self.semantic.search(query, count) + self.keywords.search(
            query, count
        )
        return list({match.document_id: match for match in matches}.values())

    def features(self, query: str, document_ids: Sequence[int]) -> np.ndarray:
        return np.column_stack(
            [
                self.semantic.scores(query, document_ids),
                np.log1p(self.keywords.scores(query, document_ids)),
                self.keywords.coverage(query, document_ids),
            ]
        )
