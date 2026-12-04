import argparse
import unittest
from unittest.mock import patch
from urllib.error import URLError

from release_radar import report_for, summarize, target


def run(run_id, workflow_id, status, conclusion, created_at):
    return dict(id=run_id, workflow_id=workflow_id, name=f"Workflow {workflow_id}",
                status=status, conclusion=conclusion, created_at=created_at,
                head_sha="123456789", html_url=f"https://github.com/o/r/actions/runs/{run_id}")


class ReleaseRadarTests(unittest.TestCase):
    def test_explicit_and_default_branch(self):
        self.assertEqual(target("austugal/shipwrecks:master"), ("austugal/shipwrecks", "master"))
        self.assertEqual(target("austugal/lantern"), ("austugal/lantern", "main"))
        for invalid in ("https://github.com/a/b", "a/..", "a/b:"):
            with self.assertRaises(argparse.ArgumentTypeError):
                target(invalid)

    def test_latest_run_replaces_an_old_failure(self):
        rows = [run(1, 21, "completed", "failure", "2026-12-01T10:00:00Z"),
                run(3, 21, "completed", "success", "2026-12-01T12:00:00Z"),
                run(2, 22, "in_progress", None, "2026-12-01T11:00:00Z")]
        results = summarize(rows)
        self.assertEqual([row["status"] for row in results], ["success", "in_progress"])
        self.assertTrue(results[0]["url"].endswith("/3"))

    def test_empty_branch_is_not_a_pass(self):
        with patch("release_radar.get_runs", return_value=[]):
            self.assertEqual(report_for("a/b", "main"), {"repo": "a/b", "branch": "main", "workflows": []})

    def test_network_error_is_not_a_pass(self):
        with patch("release_radar.get_runs", side_effect=URLError("timeout")):
            result = report_for("a/b", "main")
        self.assertIn("error", result)
        self.assertEqual(result["workflows"], [])
