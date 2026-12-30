from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from config import APP_VERSION, MAX_QUERY_LENGTH, MIN_QUERY_LENGTH

QueryText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=MIN_QUERY_LENGTH,
        max_length=MAX_QUERY_LENGTH,
    ),
]


class HealthStatus(BaseModel):
    status: Literal["hello world"] = "hello world"
    version: str = APP_VERSION


class SearchResult(BaseModel):
    id: int
    texte: str
    score: float


class ComparisonResult(BaseModel):
    semantique: list[SearchResult]
    mots_cles: list[SearchResult]


class FeedbackRequest(BaseModel):
    q: QueryText
    id: int
    utile: bool
