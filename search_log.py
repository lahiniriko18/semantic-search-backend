import csv
import threading
from collections import deque
from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean

from config import DEFAULT_RESULT_COUNT
from hybrid_engine import HybridEngine
from keyword_engine import tokenize

# Au-delà (environ 100 000 recherches), le fichier est archivé et un nouveau commence.
MAX_BYTES = 5_000_000


@dataclass(frozen=True)
class SearchStats:
    """Mesures d'une recherche. Le texte de la requête n'est jamais conservé."""

    score_premier: float
    score_moyen: float
    nombre_mots: int
    mots_connus: float


COLUMNS = ["date", *(field.name for field in fields(SearchStats))]


def measure(engine: HybridEngine, query: str) -> SearchStats:
    # Similarité cosinus, et non score appris : elle ne change pas d'un
    # réentraînement à l'autre, donc deux périodes restent comparables.
    scores = [m.score for m in engine.semantic.search(query, DEFAULT_RESULT_COUNT)]
    return SearchStats(
        score_premier=scores[0],
        score_moyen=round(mean(scores), 3),
        nombre_mots=len(tokenize(query)),
        mots_connus=round(engine.keywords.known_share(query), 3),
    )


class SearchLog:
    """Mesures des recherches, dans un fichier CSV écrit par un seul processus."""

    def __init__(self, path: Path, max_bytes: int = MAX_BYTES) -> None:
        self._path = path
        self._max_bytes = max_bytes
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def add(self, stats: SearchStats) -> None:
        date = datetime.now(UTC).isoformat(timespec="seconds")
        with self._lock:
            if self._path.exists() and self._path.stat().st_size >= self._max_bytes:
                self._path.replace(self._path.with_suffix(".old.csv"))
            is_new = not self._path.exists()
            with self._path.open("a", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, COLUMNS)
                if is_new:
                    writer.writeheader()
                writer.writerow({"date": date, **asdict(stats)})

    def recent(self, count: int) -> str:
        """Dernières mesures, au format CSV avec la ligne de titres."""
        header = ",".join(COLUMNS) + "\n"
        with self._lock:
            if not self._path.exists():
                return header
            with self._path.open(encoding="utf-8") as file:
                next(file, None)
                return header + "".join(deque(file, maxlen=count))


def record_search(engine: HybridEngine, log: SearchLog, query: str) -> None:
    log.add(measure(engine, query))
