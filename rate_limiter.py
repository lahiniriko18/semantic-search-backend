import math
import time
from collections import Counter
from collections.abc import Callable

from fastapi import HTTPException, Request

WINDOW_SECONDS = 60


class RateLimiter:
    """Dépendance FastAPI : limite le nombre de requêtes par minute et par adresse IP.

    Les compteurs sont en mémoire : ils ne sont valables que pour un seul processus.
    """

    def __init__(
        self, limit: int, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self._clock = clock
        self._window_start = clock()
        self._counts: Counter[str] = Counter()

    # `async` : exécuté dans la boucle d'événements, donc sans accès concurrent aux
    # compteurs, et un refus n'occupe aucun thread de recherche.
    async def __call__(self, request: Request) -> None:
        now = self._clock()
        if now - self._window_start >= WINDOW_SECONDS:
            self._window_start = now
            self._counts.clear()

        client = request.client.host if request.client else ""
        if self._counts[client] >= self.limit:
            retry_after = math.ceil(self._window_start + WINDOW_SECONDS - now)
            raise HTTPException(
                status_code=429,
                detail="Trop de requêtes, réessayez dans une minute",
                headers={"Retry-After": str(retry_after)},
            )
        self._counts[client] += 1
