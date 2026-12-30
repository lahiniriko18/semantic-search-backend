"""Lit l'historique des versions DVC dans la branche Git `dvc-data`."""

import json
import subprocess

METRICS_FILE = "metrics.json"
# Assez pour suivre l'évolution sans surcharger la page.
MAX_VERSIONS = 50


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], check=True, capture_output=True, text=True
    ).stdout


def load_versions(ref: str) -> list[dict]:
    """Versions de la plus ancienne à la plus récente, sans aucun texte de requête."""
    exists = subprocess.run(
        ["git", "rev-parse", "--quiet", "--verify", ref], capture_output=True
    )
    if exists.returncode:
        return []
    log = git(
        "log", f"--max-count={MAX_VERSIONS}", "--format=%H %cI", ref, "--", METRICS_FILE
    )
    versions = []
    for line in reversed(log.splitlines()):
        commit, date = line.split()
        metrics = json.loads(git("show", f"{commit}:{METRICS_FILE}"))
        scores = metrics["rang_reciproque_moyen"]
        versions.append(
            {
                "id": commit[:7],
                "date": date[:10],
                "votes": metrics["avis"],
                "score": scores["appris"],
                "baseline": scores["semantique"],
                "accepted": metrics["modele_remplace"],
            }
        )
    return versions
