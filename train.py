from config import FEEDBACK_PATH, RANKER_PATH
from feedback_store import FeedbackStore
from hybrid_engine import HybridEngine
from keyword_engine import KeywordEngine
from ranker_training import RankerTrainer, load_training_queries
from search_engine import SearchEngine


def main() -> None:
    semantic = SearchEngine.load()
    engine = HybridEngine(semantic, KeywordEngine(semantic.documents))
    trainer = RankerTrainer(
        engine, FeedbackStore(FEEDBACK_PATH), RANKER_PATH, load_training_queries()
    )
    trainer.load_or_train()
    report = trainer.retrain()
    print(f"Exemples : {report.example_count} (dont {report.feedback_count} avis)")
    print(f"Score actuel : {report.current_score:.3f}")
    print(f"Nouveau score : {report.new_score:.3f}")
    print("Modèle remplacé" if report.accepted else "Modèle refusé : moins bon")


if __name__ == "__main__":
    main()
