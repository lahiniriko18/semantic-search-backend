"""Mesure les requêtes de référence et de démonstration, pour la surveillance."""

from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from config import MONITORING_DIR, OFF_TOPIC_QUERIES_PATH, REFERENCE_PATH
from evaluation import TEST_CASES
from hybrid_engine import HybridEngine
from keyword_engine import KeywordEngine
from ranker_training import load_training_queries
from search_engine import SearchEngine
from search_log import measure


def save_measures(engine: HybridEngine, queries: Iterable[str], path: Path) -> None:
    rows = [asdict(measure(engine, query)) for query in queries]
    pd.DataFrame(rows).to_csv(path, index=False)
    print(f"{path.name} : {len(rows)} requêtes")


def main() -> None:
    semantic = SearchEngine.load()
    engine = HybridEngine(semantic, KeywordEngine(semantic.documents))
    MONITORING_DIR.mkdir(exist_ok=True)
    off_topic = pd.read_csv(OFF_TOPIC_QUERIES_PATH)["requete"]
    save_measures(engine, load_training_queries(), REFERENCE_PATH)
    save_measures(engine, TEST_CASES, MONITORING_DIR / "demo_habituelle.csv")
    save_measures(engine, off_topic, MONITORING_DIR / "demo_hors_sujet.csv")


if __name__ == "__main__":
    main()
