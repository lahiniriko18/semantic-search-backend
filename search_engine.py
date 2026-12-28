from dataclasses import dataclass
from typing import Self

import faiss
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
        self._model = model
        self._index = index
        self._documents = documents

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

    def search(self, query: str, k: int) -> list[Match]:
        vector = self._model.encode([query], normalize_embeddings=True)
        # Au-delà du nombre de documents, FAISS complète avec l'indice -1,
        # que pandas interpréterait comme le dernier document.
        scores, positions = self._index.search(vector, min(k, self._index.ntotal))
        return [
            self._to_match(int(position), float(score))
            for score, position in zip(scores[0], positions[0])
        ]

    def _to_match(self, position: int, score: float) -> Match:
        document = self._documents.iloc[position]
        return Match(int(document["id"]), document["texte"], round(score, 3))
