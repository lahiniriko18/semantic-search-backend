import math
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

import numpy as np
import pandas as pd

from search_engine import Match

# Paramètres usuels de BM25 : saturation de la fréquence d'un mot et
# pénalisation des textes longs.
K1 = 1.5
B = 0.75

STOP_WORDS = frozenset(
    """
    a au aux avec ce ces cette comme comment dans de des du elle elles en est et
    il ils je la le les leur leurs lui mais me mes mon ne nos notre nous on ou
    par pas pour qu quand que quel quelle quelles quels qui quoi sa sans se ses
    si son sont sur ta te tes ton tu un une vos votre vous
    """.split()
)


def tokenize(text: str) -> list[str]:
    """Découpe en mots, sans accents, majuscules ni mots vides."""
    decomposed = unicodedata.normalize("NFD", text.lower().replace("œ", "oe"))
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return [
        word
        for word in re.findall(r"\w+", without_accents)
        if len(word) > 1 and word not in STOP_WORDS
    ]


class KeywordEngine:
    """Recherche classique par mots exacts (BM25), pour comparaison."""

    def __init__(self, documents: pd.DataFrame) -> None:
        self._documents = documents
        self._positions = {
            int(document_id): position
            for position, document_id in enumerate(documents["id"])
        }
        self._word_counts = [Counter(tokenize(text)) for text in documents["texte"]]
        self._lengths = [counts.total() for counts in self._word_counts]
        self._average_length = max(sum(self._lengths) / len(self._lengths), 1)
        document_frequencies = Counter(
            word for counts in self._word_counts for word in counts
        )
        total = len(documents)
        self._idf = {
            word: math.log(1 + (total - frequency + 0.5) / (frequency + 0.5))
            for word, frequency in document_frequencies.items()
        }

    def search(self, query: str, k: int) -> list[Match]:
        """Renvoie au plus k documents contenant au moins un mot de la requête."""
        words = set(tokenize(query))
        scores = [
            (self._score(words, position), position)
            for position in range(len(self._documents))
        ]
        best = sorted(
            (item for item in scores if item[0] > 0),
            key=lambda item: (-item[0], item[1]),
        )
        return [self._to_match(position, score) for score, position in best[:k]]

    def scores(self, query: str, document_ids: Sequence[int]) -> np.ndarray:
        """Score BM25 de chacun des documents pour la requête."""
        words = set(tokenize(query))
        return np.array(
            [self._score(words, self._positions[id_]) for id_ in document_ids],
            dtype=float,
        )

    def coverage(self, query: str, document_ids: Sequence[int]) -> np.ndarray:
        """Part des mots de la requête présents dans chacun des documents."""
        words = set(tokenize(query))
        return np.array(
            [
                len(words & self._word_counts[self._positions[id_]].keys())
                / max(len(words), 1)
                for id_ in document_ids
            ],
            dtype=float,
        )

    def known_share(self, query: str) -> float:
        """Part des mots de la requête présents quelque part dans le corpus."""
        words = set(tokenize(query))
        return len(words & self._idf.keys()) / max(len(words), 1)

    def _score(self, words: set[str], position: int) -> float:
        counts = self._word_counts[position]
        length_ratio = self._lengths[position] / self._average_length
        return sum(
            self._idf[word]
            * counts[word]
            * (K1 + 1)
            / (counts[word] + K1 * (1 - B + B * length_ratio))
            for word in words
            if word in counts
        )

    def _to_match(self, position: int, score: float) -> Match:
        document = self._documents.iloc[position]
        return Match(int(document["id"]), document["texte"], round(score, 3))
