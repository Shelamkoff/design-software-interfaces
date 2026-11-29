"""Ensure reporting rejects mismatched experiments and never invents grades."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parents[1] / "evals"
sys.path.insert(0, str(EVALS))
import report


def row(arm, invoked, **settings):
    return {"id": "example", "trial": 1, "arm": arm, "status": "completed",
            "revision": "rev", "skill_sha256": "skill", "suite_sha256": "suite",
            "prompt_sha256": "prompt",
            "result": {"answer": arm, "model": "m", "agent": "a",
                       "agent_version": "1", "settings": settings, "invoked": invoked}}


class ReportTests(unittest.TestCase):
    def test_ungraded_does_not_imply_pass(self):
        before, after = row("baseline", False), row("skill", True)
        result = report.compare({("example", 1): before}, {("example", 1): after},
                                {"example": {"must": ["required"], "avoid": ["bad"]}}, {})
        self.assertEqual(result["counts"], {"not_fully_graded": 1})

    def test_settings_must_match(self):
        with self.assertRaisesRegex(ValueError, "settings differ"):
            report.compare({("example", 1): row("baseline", False, seed=1)},
                           {("example", 1): row("skill", True, seed=2)}, {}, {})

    def test_unknown_invocation_is_separate(self):
        result = report.compare({("example", 1): row("baseline", False)},
                                {("example", 1): row("skill", None)}, {}, {})
        self.assertEqual(result["counts"], {"unverified_invocation": 1})

    def test_grading_is_bound_to_answer_and_rubric(self):
        before, after = row("baseline", False), row("skill", True)
        rubric = {"example": {"must": ["required"], "avoid": ["bad"]}}
        grades = {("example", 1, "baseline"): {"answer_sha256": report.digest("baseline"),
                                              "must": [False], "avoid": [False]},
                  ("example", 1, "skill"): {"answer_sha256": report.digest("skill"),
                                           "must": [True], "avoid": [False]}}
        result = report.compare({("example", 1): before}, {("example", 1): after}, rubric, grades)
        self.assertEqual(result["counts"], {"improvement": 1})
        grades[("example", 1, "skill")]["answer_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "Grade answer mismatch"):
            report.compare({("example", 1): before}, {("example", 1): after}, rubric, grades)

    def test_trigger_unknown_is_not_false_negative(self):
        result = report.trigger_report({("example", 1): row("trigger", None)}, {"example": True})
        self.assertEqual(list(result.values()), [{"unknown_positive": 1}])


if __name__ == "__main__":
    unittest.main()
