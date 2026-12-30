"""Crée le site des rapports : recherches en ligne et deux démonstrations."""

import argparse
from datetime import UTC, datetime
from html import escape
from pathlib import Path

from config import MONITORING_DIR
from monitor import NotEnoughSearches, create_report

PAGE = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Surveillance de la recherche sémantique</title>
<style>
body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 44rem; margin: 3rem auto;
  padding: 0 1rem; color: #1e293b; }}
section {{ border-top: 1px solid #cbd5e1; padding: 1rem 0; }}
h2 {{ font-size: 1.1rem; margin: 0; }}
p {{ margin: .25rem 0; }}
.note {{ color: #64748b; }}
</style>
</head>
<body>
<h1>Surveillance de la recherche sémantique</h1>
<p>Chaque rapport compare des recherches à un usage normal. Une dérive indique que
les recherches ont changé. Le texte des recherches n'est jamais enregistré.</p>
{sections}
<p class="note">Mis à jour le {date} (UTC)</p>
</body>
</html>
"""


def section(title: str, note: str, searches_path: Path, report_path: Path) -> str:
    try:
        result = str(create_report(searches_path, report_path))
        link = f'<p><a href="{report_path.name}">Ouvrir le rapport Evidently</a></p>'
    except FileNotFoundError:
        result, link = "Mesures indisponibles : l'API n'a pas répondu", ""
    except NotEnoughSearches as error:
        result, link = f"Pas encore assez de données. {error}", ""
    print(f"{title} : {result}")
    return (
        f'<section><h2>{escape(title)}</h2><p class="note">{escape(note)}</p>'
        f"<p><strong>{escape(result)}</strong></p>{link}</section>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recherches", type=Path, help="mesures de l'API en ligne")
    parser.add_argument("site", type=Path, help="dossier à créer")
    options = parser.parse_args()
    options.site.mkdir(parents=True, exist_ok=True)

    sections = [
        section(
            "Recherches en ligne",
            "Vraies recherches des visiteurs.",
            options.recherches,
            options.site / "production.html",
        ),
        section(
            "Démonstration : recherches habituelles",
            "Requêtes simulées sur des sujets du corpus.",
            MONITORING_DIR / "demo_habituelle.csv",
            options.site / "demo_habituelle.html",
        ),
        section(
            "Démonstration : recherches hors sujet",
            "Requêtes simulées sur des sujets absents du corpus.",
            MONITORING_DIR / "demo_hors_sujet.csv",
            options.site / "demo_hors_sujet.html",
        ),
    ]
    date = datetime.now(UTC).strftime("%d/%m/%Y à %H:%M")
    page = PAGE.format(sections="\n".join(sections), date=date)
    (options.site / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
