"""Compare des recherches à la référence et crée un rapport Evidently."""

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path

# Evidently envoie des statistiques d'usage par défaut : à couper avant l'import.
os.environ["DO_NOT_TRACK"] = "1"

import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.presets import DataDriftPreset

from config import REFERENCE_PATH, REPORT_PATH, SEARCH_LOG_PATH

COLUMNS = ["score_premier", "score_moyen", "nombre_mots", "mots_connus"]
# En dessous, une différence peut être due au hasard.
MIN_SEARCHES = 20
# Dérive globale si au moins la moitié des mesures ont changé.
DRIFT_SHARE = 0.5
# Seuil d'Evidently pour une mesure, avec peu de données.
P_VALUE = 0.05


class NotEnoughSearches(ValueError):
    pass


@dataclass(frozen=True)
class DriftResult:
    search_count: int
    drifted: frozenset[str]

    @property
    def detected(self) -> bool:
        return len(self.drifted) / len(COLUMNS) >= DRIFT_SHARE

    def __str__(self) -> str:
        verdict = "Dérive détectée" if self.detected else "Pas de dérive"
        return (
            f"{verdict} : {len(self.drifted)} mesure(s) sur {len(COLUMNS)} "
            f"ont changé ({self.search_count} recherches)"
        )


def create_report(searches_path: Path, report_path: Path) -> DriftResult:
    searches = pd.read_csv(searches_path)[COLUMNS]
    if len(searches) < MIN_SEARCHES:
        raise NotEnoughSearches(
            f"{len(searches)} recherche(s) : il en faut au moins {MIN_SEARCHES}"
        )
    definition = DataDefinition(numerical_columns=COLUMNS)
    result = Report([DataDriftPreset(columns=COLUMNS, drift_share=DRIFT_SHARE)]).run(
        Dataset.from_pandas(searches, data_definition=definition),
        Dataset.from_pandas(
            pd.read_csv(REFERENCE_PATH)[COLUMNS], data_definition=definition
        ),
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    result.save_html(str(report_path))
    return DriftResult(len(searches), drifted_columns(json.loads(result.json())))


def drifted_columns(report: dict) -> frozenset[str]:
    """Mesures signalées par Evidently, d'après leur probabilité (p-value)."""
    values = {metric["metric_name"]: metric["value"] for metric in report["metrics"]}
    drifted = frozenset(
        column
        for column in COLUMNS
        for name, value in values.items()
        if name.startswith(f"ValueDrift(column={column},") and value < P_VALUE
    )
    expected = next(
        value["count"]
        for name, value in values.items()
        if name.startswith("DriftedColumnsCount")
    )
    # Garde-fou : le format du rapport peut changer avec la version d'Evidently.
    if len(drifted) != expected:
        raise RuntimeError(f"Dérives lues : {len(drifted)}, attendues : {expected}")
    return drifted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recherches", nargs="?", type=Path, default=SEARCH_LOG_PATH)
    parser.add_argument("--rapport", type=Path, default=REPORT_PATH)
    options = parser.parse_args()
    try:
        print(create_report(options.recherches, options.rapport))
    except (FileNotFoundError, NotEnoughSearches) as error:
        parser.error(str(error))
    print(f"Rapport : {options.rapport}")


if __name__ == "__main__":
    main()
