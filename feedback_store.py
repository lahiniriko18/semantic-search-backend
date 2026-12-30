import csv
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

COLUMNS = ["date", "requete", "id", "utile"]


@dataclass(frozen=True)
class Feedback:
    query: str
    document_id: int
    useful: bool


class FeedbackStore:
    """Avis des utilisateurs, dans un fichier CSV écrit par un seul processus."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            self._append(COLUMNS)
        self._count = len(self.all())

    def add(self, feedback: Feedback) -> int:
        """Enregistre un avis et renvoie le nombre total d'avis."""
        date = datetime.now(UTC).isoformat(timespec="seconds")
        with self._lock:
            self._append(
                [date, feedback.query, feedback.document_id, int(feedback.useful)]
            )
            self._count += 1
            return self._count

    def all(self) -> list[Feedback]:
        with self._lock, self._path.open(encoding="utf-8", newline="") as file:
            return [
                Feedback(row["requete"], int(row["id"]), row["utile"] == "1")
                for row in csv.DictReader(file)
            ]

    def export(self) -> bytes:
        with self._lock:
            return self._path.read_bytes()

    def _append(self, row: list[str | int]) -> None:
        with self._path.open("a", encoding="utf-8", newline="") as file:
            csv.writer(file).writerow(row)
