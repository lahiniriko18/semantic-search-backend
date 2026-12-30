from config import FEEDBACK_PATH, RANKER_PATH
from evaluation import TEST_CASES, TOP_K, first_relevant_rank, mean_reciprocal_rank
from feedback_store import FeedbackStore
from hybrid_engine import HybridEngine
from keyword_engine import KeywordEngine
from ranker_training import RankerTrainer, load_training_queries
from search_engine import SearchEngine


def main() -> None:
    semantic = SearchEngine.load()
    keywords = KeywordEngine(semantic.documents)
    learned = HybridEngine(semantic, keywords)
    RankerTrainer(
        learned, FeedbackStore(FEEDBACK_PATH), RANKER_PATH, load_training_queries()
    ).load_or_train()

    engines = {"Mots-clés": keywords, "Sémantique": semantic, "Appris": learned}
    for name, engine in engines.items():
        print(name)
        found = 0
        for query, expected_ids in TEST_CASES.items():
            rank = first_relevant_rank(engine, query, expected_ids)
            found += rank is not None
            print(f"  {rank or 'ÉCHEC':<5} {query}")
        print(f"  Top-{TOP_K} : {found}/{len(TEST_CASES)}")
        print(f"  Rang réciproque moyen : {mean_reciprocal_rank(engine):.3f}")


if __name__ == "__main__":
    main()
