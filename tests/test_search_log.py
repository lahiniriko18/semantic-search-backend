import tempfile
import unittest
from dataclasses import replace
from io import StringIO
from pathlib import Path

import pandas as pd

from search_log import COLUMNS, SearchLog, SearchStats

STATS = SearchStats(
    score_premier=0.5, score_moyen=0.4, nombre_mots=2, mots_connus=1.0
)


class SearchLogTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "searches.csv"

    def test_header_is_written_once_across_restarts(self) -> None:
        SearchLog(self.path).add(STATS)
        SearchLog(self.path).add(STATS)
        rows = pd.read_csv(self.path)
        self.assertEqual(list(rows.columns), COLUMNS)
        self.assertEqual(rows["score_premier"].tolist(), [0.5, 0.5])

    def test_full_log_is_archived_so_the_disk_never_fills_up(self) -> None:
        log = SearchLog(self.path, max_bytes=1)
        for _ in range(3):
            log.add(STATS)
        self.assertEqual(len(pd.read_csv(self.path)), 1)
        self.assertEqual(
            sorted(p.name for p in self.path.parent.iterdir()),
            ["searches.csv", "searches.old.csv"],
        )

    def test_recent_returns_the_last_measures_with_a_header(self) -> None:
        log = SearchLog(self.path)
        self.assertEqual(log.recent(2), ",".join(COLUMNS) + "\n")
        for count in (1, 2, 3):
            log.add(replace(STATS, nombre_mots=count))
        rows = pd.read_csv(StringIO(log.recent(2)))
        self.assertEqual(rows["nombre_mots"].tolist(), [2, 3])


if __name__ == "__main__":
    unittest.main()
