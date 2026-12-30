import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from dvc_trigger import request_version


class RequestVersionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.urlopen = patch("dvc_trigger.urlopen").start()
        patch("dvc_trigger.DVC_TRIGGER_TOKEN", "jeton").start()
        self.addCleanup(patch.stopall)

    def test_workflow_is_started_on_develop(self) -> None:
        request_version()
        request = self.urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")
        self.assertTrue(request.full_url.endswith("/workflows/dvc.yml/dispatches"))
        self.assertEqual(json.loads(request.data), {"ref": "develop"})
        self.assertEqual(request.get_header("Authorization"), "Bearer jeton")

    def test_nothing_is_sent_without_a_token(self) -> None:
        with patch("dvc_trigger.DVC_TRIGGER_TOKEN", ""):
            request_version()
        self.urlopen.assert_not_called()

    def test_failures_are_logged_without_the_token(self) -> None:
        errors = (
            HTTPError("https://api.github.com", 401, "jeton", {}, None),
            URLError("jeton"),
            TimeoutError("jeton"),
            ValueError("jeton"),
        )
        for error in errors:
            with self.subTest(error=type(error).__name__):
                self.urlopen.side_effect = error
                with self.assertLogs("uvicorn.error", "WARNING") as logs:
                    request_version()
                self.assertNotIn("jeton", " ".join(logs.output))


if __name__ == "__main__":
    unittest.main()
