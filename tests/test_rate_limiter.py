import unittest

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from main import app, feedback_limiter, search_limiter
from rate_limiter import WINDOW_SECONDS, RateLimiter


class RateLimiterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.now = 0.0
        self.api = FastAPI()
        limiter = RateLimiter(limit=2, clock=lambda: self.now)

        @self.api.get("/", dependencies=[Depends(limiter)])
        def home() -> None:
            return None

        self.client = TestClient(self.api)

    def test_requests_above_the_limit_are_rejected_until_the_next_window(self) -> None:
        self.assertEqual([self.client.get("/").status_code for _ in range(2)], [200] * 2)
        self.now = 20.5
        response = self.client.get("/")
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers["retry-after"], "40")

        self.now = WINDOW_SECONDS
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_each_client_has_its_own_limit(self) -> None:
        for _ in range(3):
            self.client.get("/")
        other = TestClient(self.api, client=("192.0.2.1", 1234))
        self.assertEqual(other.get("/").status_code, 200)


class ApiLimitsTest(unittest.TestCase):
    def setUp(self) -> None:
        for limiter in (search_limiter, feedback_limiter):
            app.dependency_overrides[limiter] = RateLimiter(limit=0)
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app)

    def test_costly_routes_are_limited(self) -> None:
        # Le frontend doit pouvoir lire le refus : les en-têtes CORS restent présents.
        headers = {"Origin": "http://localhost:3000"}
        vote = {"q": "test", "id": 1, "utile": True}
        for response in (
            self.client.get("/search", params={"q": "test"}, headers=headers),
            self.client.get("/compare", params={"q": "test"}, headers=headers),
            self.client.post("/feedback", json=vote, headers=headers),
        ):
            with self.subTest(url=str(response.url)):
                self.assertEqual(response.status_code, 429)
                self.assertEqual(
                    response.headers["access-control-allow-origin"], headers["Origin"]
                )

    def test_health_is_never_limited(self) -> None:
        self.assertEqual(self.client.get("/health").status_code, 200)


if __name__ == "__main__":
    unittest.main()
