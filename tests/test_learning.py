import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

from feedback_store import Feedback, FeedbackStore
from hybrid_engine import HybridEngine
from keyword_engine import KeywordEngine
from main import app, get_engine, get_feedback_store, get_trainer
from ranker_training import RankerTrainer
from search_engine import SearchEngine
from tests.test_search import FakeModel, build_index

DOCUMENTS = pd.DataFrame(
    {"id": [10, 11, 12], "texte": ["chat noir", "chien blanc", "oiseau bleu"]}
)
# Le faux modèle place toujours le document 10 en tête, à l'inverse des mots.
QUERIES = {"chien": {11}, "oiseau": {12}, "blanc": {11}, "bleu": {12}}


class LearningTestCase(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.engine = HybridEngine(
            SearchEngine(FakeModel(), build_index(), DOCUMENTS),
            KeywordEngine(DOCUMENTS),
        )
        self.store = FeedbackStore(self.directory / "feedback.csv")
        self.ranker_path = self.directory / "ranker.pkl"

    def trainer(self, evaluation_cases: dict[str, set[int]]) -> RankerTrainer:
        return RankerTrainer(
            self.engine, self.store, self.ranker_path, QUERIES, evaluation_cases
        )


class RankerTrainingTest(LearningTestCase):
    def test_better_model_is_saved_and_used(self) -> None:
        self.assertEqual(self.engine.search("chien blanc", 1)[0].document_id, 10)
        report = self.trainer({"chien blanc": {11}}).retrain()
        self.assertTrue(report.accepted)
        self.assertGreater(report.new_score, report.current_score)
        self.assertTrue(self.ranker_path.exists())
        self.assertEqual(self.engine.search("chien blanc", 1)[0].document_id, 11)

    def test_worse_model_is_rejected(self) -> None:
        report = self.trainer({"chien blanc": {10}}).retrain()
        self.assertFalse(report.accepted)
        self.assertFalse(self.ranker_path.exists())
        self.assertIsNone(self.engine.ranker)

    def test_saved_model_is_loaded(self) -> None:
        trainer = self.trainer({"chien blanc": {11}})
        trainer.retrain()
        self.engine.ranker = None
        with patch.object(trainer, "retrain") as retrain:
            trainer.load_or_train()
        retrain.assert_not_called()
        self.assertIsNotNone(self.engine.ranker)

    def test_training_is_tracked(self) -> None:
        for expected_id, accepted in ((11, True), (10, False)):
            self.engine.ranker = None
            with self.subTest(accepted=accepted), patch(
                "ranker_training.log_training"
            ) as log_training:
                self.trainer({"chien blanc": {expected_id}}).retrain()
                tracked = log_training.call_args.kwargs
                self.assertEqual(tracked["metrics"]["accepte"], float(accepted))
                self.assertEqual(
                    tracked["model_path"], self.ranker_path if accepted else None
                )

    def test_unreachable_mlflow_does_not_stop_training(self) -> None:
        environment = {"MLFLOW_TRACKING_URI": "http://127.0.0.1:9"}
        with (
            patch.dict("os.environ", environment),
            self.assertLogs("uvicorn.error", "WARNING"),
        ):
            report = self.trainer({"chien blanc": {11}}).retrain()
        self.assertTrue(report.accepted)

    def test_feedback_on_removed_documents_is_ignored(self) -> None:
        self.store.add(Feedback("chien", 11, True))
        self.store.add(Feedback("chien", 999, True))
        report = self.trainer({"chien blanc": {11}}).retrain()
        self.assertEqual(report.feedback_count, 1)


class FeedbackStoreTest(LearningTestCase):
    def test_feedback_survives_a_restart(self) -> None:
        feedback = Feedback('virgule, "guillemets"\net retour', 10, False)
        self.store.add(feedback)
        reopened = FeedbackStore(self.directory / "feedback.csv")
        self.assertEqual(reopened.all(), [feedback])
        self.assertEqual(reopened.add(feedback), 2)


class FeedbackApiTest(LearningTestCase):
    def setUp(self) -> None:
        super().setUp()
        trainer = self.trainer({"chien blanc": {11}})
        self.retrain = patch.object(trainer, "retrain").start()
        self.addCleanup(patch.stopall)
        app.dependency_overrides[get_engine] = lambda: self.engine
        app.dependency_overrides[get_feedback_store] = lambda: self.store
        app.dependency_overrides[get_trainer] = lambda: trainer
        self.addCleanup(app.dependency_overrides.clear)
        self.client = TestClient(app)

    def send(self, **changes: object) -> int:
        body = {"q": "chien", "id": 11, "utile": True} | changes
        return self.client.post("/feedback", json=body).status_code

    def test_feedback_is_stored(self) -> None:
        self.assertEqual(self.send(q="  chien "), 204)
        self.assertEqual(self.store.all(), [Feedback("chien", 11, True)])

    def test_invalid_feedback_is_rejected(self) -> None:
        self.assertEqual(self.send(id=999), 404)
        self.assertEqual(self.send(q=" "), 422)
        self.assertEqual(self.send(utile="peut-être"), 422)
        self.assertEqual(self.store.all(), [])

    def test_retraining_starts_after_enough_feedback(self) -> None:
        with (
            patch("main.RETRAIN_EVERY", 2),
            patch("main.request_version") as request_version,
        ):
            self.send()
            self.retrain.assert_not_called()
            request_version.assert_not_called()
            self.send()
            self.retrain.assert_called_once()
            request_version.assert_called_once()

    def test_export_requires_the_token(self) -> None:
        self.send()

        def export(token: str | None) -> tuple[int, str]:
            headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
            response = self.client.get("/feedback/export", headers=headers)
            return response.status_code, response.text

        with patch("main.EXPORT_TOKEN", "secret"):
            self.assertEqual(export(None)[0], 403)
            self.assertEqual(export("faux")[0], 403)
            status, text = export("secret")
            self.assertEqual(status, 200)
            self.assertIn("chien,11,1", text)
        # Sans jeton configuré, personne ne peut lire les avis.
        with patch("main.EXPORT_TOKEN", ""):
            self.assertEqual(export("")[0], 403)
            self.assertEqual(export(None)[0], 403)

    def test_browser_can_send_feedback_from_the_frontend(self) -> None:
        response = self.client.options(
            "/feedback",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
