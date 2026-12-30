"""Demande à GitHub Actions de créer une version DVC après un entraînement."""

import json
import logging
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from config import DVC_TRIGGER_TOKEN, DVC_WORKFLOW_URL

TIMEOUT_SECONDS = 10

logger = logging.getLogger("uvicorn.error")


def request_version() -> None:
    """Sans jeton (en local par exemple), ne fait rien."""
    if not DVC_TRIGGER_TOKEN:
        return
    request = Request(
        DVC_WORKFLOW_URL,
        data=json.dumps({"ref": "develop"}).encode(),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {DVC_TRIGGER_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "semantic-search-backend",
        },
        method="POST",
    )
    # Une panne de GitHub ne doit pas gêner la recherche : le lancement quotidien
    # de DVC récupérera ces avis.
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS):
            logger.info("Version DVC demandée à GitHub")
    except HTTPError as error:
        logger.warning("Version DVC refusée par GitHub : HTTP %s", error.code)
    except (OSError, ValueError) as error:
        # Le type seulement : le message pourrait contenir le jeton.
        logger.warning("GitHub injoignable : %s", type(error).__name__)
