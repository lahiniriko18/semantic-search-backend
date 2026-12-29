from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from typing import Self

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

from config import CLEAN_PATH, INDEX_PATH, MODEL_NAME


@dataclass(frozen=True)
class Match:
    document_id: int
    texte: str
    score: float


class SearchEngine:
    def __init__(
        self,
        model: SentenceTransformer,
        index: faiss.Index,
        documents: pd.DataFrame,
    ) -> None:
        if index.ntotal != len(documents):
            raise RuntimeError(
                f"Index désynchronisé : {index.ntotal} vecteurs pour "
                f"{len(documents)} documents. Relancez python build_index.py."
            )
        if not documents["id"].is_unique:
            raise RuntimeError("Des documents ont le même identifiant.")
        self._model = model
        self._index = index
        self._documents = documents
        self._positions = {
            int(document_id): position
            for position, document_id in enumerate(documents["id"])
        }
        # Une requête est souvent réutilisée : recherche, avis, entraînement.
        self._encode = lru_cache(maxsize=1024)(self._compute_embedding)

    @property
    def documents(self) -> pd.DataFrame:
        return self._documents

    @classmethod
    def load(cls) -> Self:
        for path in (INDEX_PATH, CLEAN_PATH):
            if not path.exists():
                raise FileNotFoundError(
                    f"{path} est introuvable. Lancez d'abord python build_index.py."
                )
        index = faiss.read_index(str(INDEX_PATH))
        documents = pd.read_csv(CLEAN_PATH)
        return cls(SentenceTransformer(MODEL_NAME), index, documents)

    def has_document(self, document_id: int) -> bool:
        return document_id in self._positions

    def scores(self, query: str, document_ids: Sequence[int]) -> np.ndarray:
        """Similarité cosinus de la requête avec chacun des documents."""
        positions = [self._positions[document_id] for document_id in document_ids]
        vectors = np.stack([self._index.reconstruct(p) for p in positions])
        return vectors @ self._encode(query)[0]

    def search(self, query: str, k: int) -> list[Match]:
        vector = self._encode(query)
        # Au-delà du nombre de documents, FAISS complète avec l'indice -1,
        # que pandas interpréterait comme le dernier document.
        scores, positions = self._index.search(vector, min(k, self._index.ntotal))
        return [
            self._to_match(int(position), float(score))
            for score, position in zip(scores[0], positions[0])
        ]

    def _compute_embedding(self, query: str) -> np.ndarray:
        return self._model.encode([query], normalize_embeddings=True)

    def _to_match(self, position: int, score: float) -> Match:
        document = self._documents.iloc[position]
        return Match(int(document["id"]), document["texte"], round(score, 3))
