import tempfile
import unittest
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from config import APP_VERSION, MAX_QUERY_LENGTH, MAX_RESULT_COUNT
from hybrid_engine import HybridEngine
from keyword_engine import KeywordEngine
from main import app, get_engine, get_search_log
from search_engine import SearchEngine
from search_log import SearchLog

VECTORS = np.array([[1, 0], [0.6, 0.8], [0, 1]], dtype="float32")
DOCUMENTS = pd.DataFrame({"id": [10, 11, 12], "texte": ["a", "b", "c"]})


class FakeModel:
    """Évite de charger le vrai modèle : toute requête pointe vers « a »."""

    def encode(self, texts: list[str], normalize_embeddings: bool) -> np.ndarray:
        return np.array([[1, 0]] * len(texts), dtype="float32")


def build_index() -> faiss.Index:
    index = faiss.IndexFlatIP(2)
    index.add(VECTORS)
    return index


class SearchApiTest(unittest.TestCase):
    def setUp(self) -> None:
        engine = HybridEngine(
            SearchEngine(FakeModel(), build_index(), DOCUMENTS),
            KeywordEngine(
                pd.DataFrame({"id": [10, 11], "texte": ["Un chat dort", "Le chien"]})
            ),
        )
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.search_log_path = Path(directory.name) / "searches.csv"
        search_log = SearchLog(self.search_log_path)
        app.dependency_overrides[get_engine] = lambda: engine
        app.dependency_overrides[get_search_log] = lambda: search_log
        self.addCleanup(app.dependency_overrides.clear)
        # Sans gestionnaire de contexte, le lifespan (vrai modèle) n'est pas exécuté.
        self.client = TestClient(app)

    def status(self, **params: str | int) -> int:
        return self.client.get("/search", params=params).status_code

    def test_results_are_sorted_by_score(self) -> None:
        response = self.client.get("/search", params={"q": "test", "k": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {"id": 10, "texte": "a", "score": 1.0},
                {"id": 11, "texte": "b", "score": 0.6},
            ],
        )

    def test_searches_are_measured_without_their_text(self) -> None:
        self.client.get("/search", params={"q": "un chat secret"})
        self.client.get("/search", params={"q": "a"})  # refusée, donc non mesurée
        content = self.search_log_path.read_text(encoding="utf-8")
        self.assertNotIn("secret", content)
        response = self.client.get("/monitoring/searches")
        self.assertEqual(response.text, content)
        self.assertIn("text/csv", response.headers["content-type"])
        rows = pd.read_csv(self.search_log_path)
        self.assertEqual(
            rows.drop(columns="date").to_dict("records"),
            [
                {
                    "score_premier": 1.0,
                    "score_moyen": 0.533,
                    "nombre_mots": 2,
                    "mots_connus": 0.5,
                }
            ],
        )

    def test_k_above_corpus_size_returns_each_document_once(self) -> None:
        response = self.client.get("/search", params={"q": "test", "k": 10})
        self.assertEqual([r["texte"] for r in response.json()], ["a", "b", "c"])

    def test_invalid_k_is_rejected(self) -> None:
        for k in (-1, 0, MAX_RESULT_COUNT + 1):
            with self.subTest(k=k):
                self.assertEqual(self.status(q="test", k=k), 422)

    def test_invalid_query_is_rejected(self) -> None:
        for q in ("", "a", "    ", "x" * (MAX_QUERY_LENGTH + 1)):
            with self.subTest(length=len(q)):
                self.assertEqual(self.status(q=q), 422)

    def test_compare_returns_both_methods(self) -> None:
        response = self.client.get("/compare", params={"q": "chat", "k": 1})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([r["texte"] for r in body["semantique"]], ["a"])
        self.assertEqual([r["texte"] for r in body["mots_cles"]], ["Un chat dort"])

    def test_cors_only_allows_the_frontend(self) -> None:
        for origin, allowed in (
            ("http://localhost:3000", "http://localhost:3000"),
            (
                "https://semantic-search-frontend.vercel.app",
                "https://semantic-search-frontend.vercel.app",
            ),
            (
                "https://semantic-search-frontend-a1b2.vercel.app",
                "https://semantic-search-frontend-a1b2.vercel.app",
            ),
            ("http://evil.example", None),
            ("https://autre-site.vercel.app", None),
            ("http://semantic-search-frontend.vercel.app", None),
            ("https://semantic-search-frontend.vercel.app.evil.example", None),
            ("https://semantic-search-frontend.evil.example/.vercel.app", None),
        ):
            with self.subTest(origin=origin):
                response = self.client.get(
                    "/search", params={"q": "test"}, headers={"Origin": origin}
                )
                self.assertEqual(
                    response.headers.get("access-control-allow-origin"), allowed
                )

    def test_health(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "hello world", "version": APP_VERSION})

    def test_home_redirects_to_docs(self) -> None:
        response = self.client.get("/", follow_redirects=False)
        self.assertEqual(response.headers["location"], "/docs")


class KeywordEngineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = KeywordEngine(
            pd.DataFrame(
                {
                    "id": [1, 2, 3],
                    "texte": [
                        "La planète Terre",
                        "Protéger la planète",
                        "Une voiture électrique",
                    ],
                }
            )
        )

    def found_ids(self, query: str, k: int = 5) -> list[int]:
        return [match.document_id for match in self.engine.search(query, k)]

    def test_documents_with_more_matching_words_come_first(self) -> None:
        self.assertEqual(self.found_ids("protéger la planète"), [2, 1])
        self.assertEqual(self.found_ids("protéger la planète", k=1), [2])

    def test_accents_and_case_are_ignored(self) -> None:
        self.assertEqual(self.found_ids("ELECTRIQUE"), [3])

    def test_no_common_word_returns_nothing(self) -> None:
        for query in ("automobile", "la une", "?!"):
            with self.subTest(query=query):
                self.assertEqual(self.found_ids(query), [])


class SearchEngineTest(unittest.TestCase):
    def test_desynchronized_index_is_rejected(self) -> None:
        with self.assertRaises(RuntimeError):
            SearchEngine(FakeModel(), build_index(), DOCUMENTS.head(2))


if __name__ == "__main__":
    unittest.main()
