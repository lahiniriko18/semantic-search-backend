"""Crée le site de surveillance : tableau de bord et rapports Evidently."""

import argparse
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from config import MONITORING_DIR, REFERENCE_PATH
from dashboard import build_versions_view, build_view, render
from model_versions import load_versions
from monitor import MIN_SEARCHES, NotEnoughSearches, create_report


def view(title: str, note: str, searches_path: Path, report_path: Path) -> dict:
    searches = pd.read_csv(searches_path) if searches_path.exists() else None
    drifted, detected, report = None, False, None
    if searches is not None:
        try:
            result = create_report(searches_path, report_path)
            drifted, detected = result.drifted, result.detected
            report = report_path.name
            print(f"{title} : {result}")
        except NotEnoughSearches as error:
            print(f"{title} : {error}")
    return build_view(
        title,
        note,
        searches,
        pd.read_csv(REFERENCE_PATH),
        MIN_SEARCHES,
        drifted,
        detected,
        report,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recherches", type=Path, help="mesures de l'API en ligne")
    parser.add_argument("site", type=Path, help="dossier à créer")
    parser.add_argument("--versions", default="origin/dvc-data", help="branche DVC")
    options = parser.parse_args()
    options.site.mkdir(parents=True, exist_ok=True)

    views = [
        view(
            "Recherches en ligne",
            "Vraies recherches des visiteurs :",
            options.recherches,
            options.site / "production.html",
        ),
        view(
            "Démo : usage habituel",
            "Recherches simulées sur des sujets des documents :",
            MONITORING_DIR / "demo_habituelle.csv",
            options.site / "demo_habituelle.html",
        ),
        view(
            "Démo : hors sujet",
            "Recherches simulées sur des sujets absents des documents :",
            MONITORING_DIR / "demo_hors_sujet.csv",
            options.site / "demo_hors_sujet.html",
        ),
        build_versions_view(load_versions(options.versions)),
    ]
    updated_at = datetime.now(UTC).strftime("%d/%m/%Y à %H:%M (UTC)")
    (options.site / "index.html").write_text(render(views, updated_at), "utf-8")


if __name__ == "__main__":
    main()
