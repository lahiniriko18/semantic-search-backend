from typing import Protocol

from search_engine import Match

TOP_K = 5

# Requête -> identifiants (colonne `id` de documents.csv) des documents acceptés.
# Ces requêtes jugent les modèles : elles ne doivent jamais servir à les entraîner.
TEST_CASES: dict[str, set[int]] = {
    "automobile propre": {0},
    "comment faire une pâte à pizza": {6},
    "protéger la planète": {25, 26},
    "animal de compagnie qui miaule": {45},
    "apprendre à une machine": {19},
    "pays de l'océan Indien avec des lémuriens": {36},
    "félin": {45},
    "toutou": {46},
    "se faire vacciner": {31},
    "gagner de l'argent de poche et le garder": {42},
    "plat italien": {6},
    "trouver du travail": {40},
    "pirates informatiques": {22},
    "dormir mieux": {32},
    "aéroport": {4},
    "jogging": {15},
    "dessert breton": {8},
    "aide financière pour l'université": {39},
    "intelligence artificielle inspirée des neurones": {18},
    "film": {44},
    "insecte qui fabrique du miel": {47},
    "SQL": {21},
    "Napoléon": {35},
    "Mozart": {43},
}


class Searcher(Protocol):
    def search(self, query: str, k: int) -> list[Match]: ...


def first_relevant_rank(
    searcher: Searcher, query: str, expected_ids: set[int]
) -> int | None:
    """Rang (à partir de 1) du premier document attendu, ou None hors du top."""
    for rank, match in enumerate(searcher.search(query, TOP_K), start=1):
        if match.document_id in expected_ids:
            return rank
    return None


def mean_reciprocal_rank(
    searcher: Searcher, cases: dict[str, set[int]] = TEST_CASES
) -> float:
    """Moyenne de 1/rang : 1.0 si le bon document est toujours premier."""
    ranks = [
        first_relevant_rank(searcher, query, expected_ids)
        for query, expected_ids in cases.items()
    ]
    return sum(1 / rank for rank in ranks if rank) / len(ranks)
