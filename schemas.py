from typing import Literal

from pydantic import BaseModel


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"


class SearchResult(BaseModel):
    texte: str
    score: float


class ComparisonResult(BaseModel):
    semantique: list[SearchResult]
    mots_cles: list[SearchResult]
