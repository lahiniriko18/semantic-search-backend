import json

from config import FEEDBACK_PATH, METRICS_PATH, RANKER_PATH
from evaluation import mean_reciprocal_rank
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
    trainer.load()
    report = trainer.retrain()
    print(f"Exemples : {report.example_count} (dont {report.feedback_count} avis)")
    print(f"Score actuel : {report.current_score:.3f}")
    print(f"Nouveau score : {report.new_score:.3f}")
    metrics = {
        "avis": report.feedback_count,
        "exemples": report.example_count,
        "modele_remplace": report.accepted,
        "rang_reciproque_moyen": {
            "mots_cles": round(mean_reciprocal_rank(engine.keywords), 3),
            "semantique": round(mean_reciprocal_rank(engine.semantic), 3),
            "appris": round(mean_reciprocal_rank(engine), 3),
        },
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print("Modèle remplacé" if report.accepted else "Modèle refusé : moins bon")


if __name__ == "__main__":
    main()
