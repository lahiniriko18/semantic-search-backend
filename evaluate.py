from keyword_engine import KeywordEngine
from search_engine import SearchEngine

TOP_K = 5

# Requête -> identifiants (colonne `id` de documents.csv) des documents acceptés.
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


def is_found(
    engine: SearchEngine | KeywordEngine, query: str, expected_ids: set[int]
) -> bool:
    return any(
        match.document_id in expected_ids for match in engine.search(query, TOP_K)
    )


def main() -> None:
    semantic_engine = SearchEngine.load()
    engines = {
        "Sémantique": semantic_engine,
        "Mots-clés": KeywordEngine(semantic_engine.documents),
    }
    for name, engine in engines.items():
        successes = 0
        print(name)
        for query, expected_ids in TEST_CASES.items():
            found = is_found(engine, query, expected_ids)
            successes += found
            print(f"  {'OK   ' if found else 'ÉCHEC'} {query}")
        print(f"  Top-{TOP_K} : {successes}/{len(TEST_CASES)}")


if __name__ == "__main__":
    main()
