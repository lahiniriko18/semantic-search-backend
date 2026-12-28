from pydantic import BaseModel


class SearchResult(BaseModel):
    texte: str
    score: float


class ComparisonResult(BaseModel):
    semantique: list[SearchResult]
    mots_cles: list[SearchResult]
