"""Prépare les données du tableau de bord de surveillance (sans Evidently)."""

import json
from collections.abc import Set
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

TEMPLATE_PATH = Path(__file__).resolve().parent / "dashboard.html"
# Au-delà, les points du graphique ne seraient plus lisibles.
MAX_POINTS = 100


@dataclass(frozen=True)
class Measure:
    column: str
    label: str
    help: str
    unit: str  # "score", "percent" ou "count"


MEASURES = (
    Measure(
        "score_premier",
        "Qualité du premier résultat",
        "Proximité de sens entre la recherche et le meilleur document (1 = identique).",
        "score",
    ),
    Measure(
        "score_moyen",
        "Qualité des 5 premiers résultats",
        "Proximité moyenne des cinq documents affichés.",
        "score",
    ),
    Measure(
        "mots_connus",
        "Mots connus",
        "Part des mots de la recherche présents dans les documents.",
        "percent",
    ),
    Measure(
        "nombre_mots",
        "Longueur des recherches",
        "Nombre de mots, sans les mots vides comme «\u00a0le\u00a0» ou «\u00a0de\u00a0».",
        "count",
    ),
)


def build_view(
    title: str,
    note: str,
    searches: pd.DataFrame | None,
    reference: pd.DataFrame,
    minimum: int,
    drifted: Set[str] | None,
    detected: bool,
    report: str | None,
) -> dict:
    """Décrit un onglet. `drifted` vaut None tant qu'aucun rapport n'est possible."""
    count = 0 if searches is None else len(searches)
    view = {
        "title": title,
        "note": note,
        "count": count,
        "minimum": minimum,
        "report": report,
        "measures": [],
        "points": [],
        "days": [],
        "normal": round(float(reference["score_premier"].mean()), 3),
    }
    if searches is None:
        status = "unavailable"
        headline = "Mesures indisponibles"
        advice = "L'API n'a pas répondu lors de la dernière mise à jour."
    elif drifted is None:
        status = "waiting"
        headline = "Pas encore assez de recherches"
        advice = (
            f"Il en manque {minimum - count} pour une comparaison fiable."
            + (" Les valeurs ci-dessous sont provisoires." if count else "")
        )
    elif not detected:
        status = "normal"
        headline = "Usage normal"
        advice = "Les recherches ressemblent à l'usage prévu. Rien à faire."
    else:
        status = "drift"
        headline = "Dérive détectée"
        is_worse = (
            "score_premier" in drifted
            and searches["score_premier"].mean() < reference["score_premier"].mean()
        )
        advice = (
            "Les visiteurs cherchent des sujets peu présents dans les documents. "
            "Ajoutez des documents sur ces sujets."
            if is_worse
            else "Les recherches ont changé, mais les résultats restent aussi proches. "
            "Ouvrez le rapport pour voir ce qui a changé."
        )
    view |= {"status": status, "headline": headline, "advice": advice}
    if count:
        view["measures"] = [
            describe(measure, searches, reference, drifted) for measure in MEASURES
        ]
        view["points"] = searches["score_premier"].tail(MAX_POINTS).tolist()
        view["days"] = daily_scores(searches)
    return view


def describe(
    measure: Measure,
    searches: pd.DataFrame,
    reference: pd.DataFrame,
    drifted: Set[str] | None,
) -> dict:
    normal, current = reference[measure.column], searches[measure.column]
    # Les parts vont de 0 à 1 ; les autres mesures n'ont pas de maximum.
    scale = 1.0 if measure.unit != "count" else float(max(normal.max(), current.max()))
    return {
        "label": measure.label,
        "help": measure.help,
        "unit": measure.unit,
        "scale": max(scale, 1.0),
        "normal": round(float(normal.mean()), 3),
        "low": round(float(normal.quantile(0.25)), 3),
        "high": round(float(normal.quantile(0.75)), 3),
        "current": round(float(current.mean()), 3),
        "changed": None if drifted is None else measure.column in drifted,
    }


def daily_scores(searches: pd.DataFrame) -> list[dict]:
    """Qualité moyenne par jour. Les démonstrations n'ont pas de date."""
    if "date" not in searches:
        return []
    days = searches["date"].str.slice(0, 10)
    groups = searches.groupby(days)["score_premier"]
    return [
        {"date": day, "score": round(float(scores.mean()), 3), "count": len(scores)}
        for day, scores in groups
    ]


def build_versions_view(versions: list[dict]) -> dict:
    """Décrit l'onglet des versions DVC du modèle."""
    view = {"title": "Versions du modèle", "versions": versions, "report": None}
    if not versions:
        return view | {
            "status": "unavailable",
            "headline": "Aucune version enregistrée",
            "advice": "DVC enregistre une version chaque jour où les avis changent.",
            "note": "",
        }
    last = versions[-1]
    return view | {
        "status": "normal",
        "headline": "Nouveau modèle accepté"
        if last["accepted"]
        else "Modèle précédent conservé",
        "advice": "Il est au moins aussi bon que le précédent."
        if last["accepted"]
        else "Le nouveau modèle était moins bon : il n'a pas été gardé.",
        "note": f"Dernière version : {last['id']}, avec {last['votes']} avis.",
    }


def render(views: list[dict], updated_at: str) -> str:
    data = json.dumps({"updated": updated_at, "views": views}, ensure_ascii=False)
    # « < » est échappé : aucune donnée ne peut fermer la balise <script>.
    return TEMPLATE_PATH.read_text(encoding="utf-8").replace(
        "__DATA__", data.replace("<", "\\u003c")
    )
