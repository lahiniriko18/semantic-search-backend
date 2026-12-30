import json
import unittest

import pandas as pd

from dashboard import MAX_POINTS, build_versions_view, build_view, render


def searches(score: float, count: int = 20) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "score_premier": [score] * count,
            "score_moyen": [score / 2] * count,
            "nombre_mots": [2] * count,
            "mots_connus": [0.5] * count,
        }
    )


def view(current, drifted=frozenset(), detected=False) -> dict:
    return build_view(
        "Titre", "Note", current, searches(0.5), 20, drifted, detected, None
    )


class DashboardTest(unittest.TestCase):
    def test_status_follows_the_drift_result(self):
        self.assertEqual(view(searches(0.5))["status"], "normal")
        self.assertEqual(view(searches(0.2), {"score_premier"}, True)["status"], "drift")
        self.assertEqual(view(searches(0.5, 3), None)["status"], "waiting")
        self.assertEqual(view(None, None)["status"], "unavailable")

    def test_documents_are_advised_only_when_results_are_worse(self):
        changed = {"score_premier", "nombre_mots"}
        worse = view(searches(0.2), changed, True)
        better = view(searches(0.8), changed, True)
        self.assertIn("Ajoutez des documents", worse["advice"])
        self.assertNotIn("Ajoutez des documents", better["advice"])

    def test_measures_tell_which_ones_changed(self):
        measures = view(searches(0.2), {"score_premier"})["measures"]
        self.assertEqual([m["changed"] for m in measures], [True, False, False, False])
        self.assertEqual((measures[0]["normal"], measures[0]["current"]), (0.5, 0.2))

    def test_no_search_yet(self):
        empty = view(searches(0.5, 0), None)
        self.assertEqual((empty["count"], empty["measures"]), (0, []))
        self.assertNotIn("ci-dessous", empty["advice"])

    def test_scores_are_grouped_by_day(self):
        current = searches(0.5, 3)
        current["score_premier"] = [0.2, 0.4, 0.9]
        current["date"] = ["2026-01-01T08:00", "2026-01-01T09:00", "2026-01-02T08:00"]
        self.assertEqual(
            view(current, None)["days"],
            [
                {"date": "2026-01-01", "score": 0.3, "count": 2},
                {"date": "2026-01-02", "score": 0.9, "count": 1},
            ],
        )

    def test_points_are_limited(self):
        self.assertEqual(len(view(searches(0.5, 500))["points"]), MAX_POINTS)

    def test_versions_tell_if_the_last_model_was_kept(self):
        version = {"id": "abc", "votes": 3, "accepted": True}
        refused = version | {"accepted": False}
        self.assertIn("accepté", build_versions_view([version])["headline"])
        self.assertIn("conservé", build_versions_view([version, refused])["headline"])
        self.assertEqual(build_versions_view([])["status"], "unavailable")

    def test_page_contains_valid_and_escaped_data(self):
        page = render([view(searches(0.5)) | {"title": "</script><b>"}], "aujourd'hui")
        start = page.index('type="application/json">') + len('type="application/json">')
        data = page[start : page.index("</script>", start)]
        self.assertEqual(json.loads(data)["views"][0]["title"], "</script><b>")


if __name__ == "__main__":
    unittest.main()
