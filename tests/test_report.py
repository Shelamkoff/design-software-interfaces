"""Ensure reporting rejects mismatched experiments and never invents grades."""
from __future__ import annotations

import sys
import tempfile
import unittest
from unittest.mock import patch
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


PLAN = {"case_ids": ["example"], "repeat": 1}


class ReportTests(unittest.TestCase):
    def test_ungraded_does_not_imply_pass(self):
        before, after = row("baseline", False), row("skill", True)
        result = report.compare({("example", 1): before}, {("example", 1): after},
                                {"example": {"must": ["required"], "avoid": ["bad"]}}, {}, PLAN)
        self.assertEqual(result["counts"], {"not_fully_graded": 1})

    def test_settings_must_match(self):
        with self.assertRaisesRegex(ValueError, "settings differ"):
            report.compare({("example", 1): row("baseline", False, seed=1)},
                           {("example", 1): row("skill", True, seed=2)}, {}, {}, PLAN)

    def test_unknown_invocation_is_separate(self):
        result = report.compare({("example", 1): row("baseline", False)},
                                {("example", 1): row("skill", None)}, {}, {}, PLAN)
        self.assertEqual(result["counts"], {"unverified_invocation": 1})

    def test_paired_context_observations_are_separate_from_settings(self):
        before, after = row("baseline", False), row("skill", True)
        before["result"].update(read_paths=[], usage={"input_tokens": 40})
        after["result"].update(read_paths=[{"path": "SKILL.md"}], usage={"input_tokens": 120})
        report_data = report.compare({("example", 1): before}, {("example", 1): after},
                                     {"example": {"must": ["required"], "avoid": ["bad"]}}, {}, PLAN)
        self.assertEqual(report_data["trials"][0]["context"], {
            "baseline": {"read_paths": [], "usage": {"input_tokens": 40}},
            "skill": {"read_paths": [{"path": "SKILL.md"}], "usage": {"input_tokens": 120}},
        })
        self.assertEqual(report_data["model_config"]["settings"], {})

    def test_grading_is_bound_to_answer_and_rubric(self):
        before, after = row("baseline", False), row("skill", True)
        rubric = {"example": {"must": ["required"], "avoid": ["bad"]}}
        rubric_sha = report.grading_context_digest(before, rubric["example"])
        grades = {("example", 1, "baseline"): {"answer_sha256": report.digest("baseline"),
                                              "rubric_sha256": rubric_sha,
                                              "must": [False], "avoid": [False]},
                  ("example", 1, "skill"): {"answer_sha256": report.digest("skill"),
                                           "rubric_sha256": rubric_sha,
                                           "must": [True], "avoid": [False]}}
        result = report.compare({("example", 1): before}, {("example", 1): after}, rubric, grades, PLAN)
        self.assertEqual(result["counts"], {"improvement": 1})
        self.assertEqual(result["trials"][0]["rubric_sha256"], rubric_sha)
        changed = {"example": {"must": ["different criterion"], "avoid": ["bad"]}}
        with self.assertRaisesRegex(ValueError, "Grade rubric or prompt mismatch"):
            report.compare({("example", 1): before}, {("example", 1): after}, changed, grades, PLAN)
        changed_before = {**before, "prompt_sha256": "new prompt"}
        changed_after = {**after, "prompt_sha256": "new prompt"}
        with self.assertRaisesRegex(ValueError, "Grade rubric or prompt mismatch"):
            report.compare({("example", 1): changed_before}, {("example", 1): changed_after},
                           rubric, grades, PLAN)
        grades[("example", 1, "skill")]["answer_sha256"] = "wrong"
        with self.assertRaisesRegex(ValueError, "Grade answer mismatch"):
            report.compare({("example", 1): before}, {("example", 1): after}, rubric, grades, PLAN)

    def test_trigger_unknown_is_not_false_negative(self):
        result = report.trigger_report({("example", 1): row("trigger", None)}, {"example": True}, PLAN)
        self.assertEqual(list(result["counts_by_config"].values()), [{"unknown_positive": 1}])
        self.assertEqual(result["missing_trials"], [])

    def test_trigger_report_preserves_observed_empty_read_trace(self):
        trial = row("trigger", False)
        trial["result"]["read_paths"] = []
        result = report.trigger_report({("example", 1): trial}, {"example": False}, PLAN)
        self.assertEqual(result["context_trials"], [{"id": "example", "trial": 1,
                         "model_config": report.model_config(trial["result"]), "read_paths": []}])

    def test_missing_both_and_one_arm_are_not_omitted(self):
        plan = {"case_ids": ["example", "other"], "repeat": 2}
        result = report.compare({("example", 1): row("baseline", False)},
                                {("example", 1): row("skill", True),
                                 ("other", 2): row("skill", True)},
                                {"example": {"must": ["required"], "avoid": ["bad"]}},
                                {}, plan)
        self.assertEqual(result["expected_pairs"], 4)
        self.assertEqual(result["counts"], {"not_fully_graded": 1, "missing_both": 2,
                                            "unpaired": 1})
        self.assertEqual(result["trials"][-1]["missing_arm"], "baseline")

    def test_error_visible_when_other_arm_absent(self):
        trial = report.compare({("example", 1): {"status": "error"}}, {}, {}, {}, PLAN)["trials"][0]
        self.assertEqual(trial["status"], "unpaired")
        self.assertEqual(trial["missing_arm"], "skill")
        self.assertEqual(trial["error_arms"], ["baseline"])

    def test_trigger_missing_trials(self):
        result = report.trigger_report({("example", 1): row("trigger", True)},
                                       {"example": True}, {"case_ids": ["example"], "repeat": 2})
        self.assertEqual(result["missing_trials"], [{"id": "example", "trial": 2}])
        self.assertEqual(result["expected_trials"], 2)

    def test_unicode_line_separators_are_preserved_in_jsonl_answers(self):
        identity = {"revision": "rev", "skill_sha256": "skill", "suite_sha256": "suite"}
        value = {**row("trigger", None), **identity, "plan": PLAN,
                 "prompt_sha256": report.digest("prompt")}
        answer = "first\u2028second\u2029third\u0085fourth"
        value["result"]["answer"] = answer
        with tempfile.TemporaryDirectory() as tmp, patch.object(report, "provenance", return_value=identity), \
                patch.object(report, "tasks", return_value=[("example", "prompt")]):
            path = Path(tmp) / "results.jsonl"
            path.write_text(report.canonical_json(value) + "\n", encoding="utf-8")
            loaded, _ = report.load_rows(path, "trigger")
            self.assertEqual(loaded[("example", 1)]["result"]["answer"], answer)
            value["result"]["answer"] = chr(0xd800)
            import json
            path.write_text(json.dumps(value, ensure_ascii=True) + "\n", encoding="utf-8")
            with self.assertRaises(UnicodeEncodeError):
                report.load_rows(path, "trigger")

    def test_load_rows_rejects_inconsistent_status_and_evidence(self):
        identity = {"revision": "rev", "skill_sha256": "skill", "suite_sha256": "suite"}
        valid = {**row("trigger", None), **identity, "plan": PLAN,
                 "prompt_sha256": report.digest("prompt")}
        bad_result = {**valid["result"], "invocation_evidence": ["not text"]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(report, "provenance", return_value=identity), \
                patch.object(report, "tasks", return_value=[("example", "prompt")]):
            path = Path(tmp) / "results.jsonl"
            for invalid in ({**valid, "status": "error", "error": "adapter: timeout"},
                            {**valid, "error": "adapter: timeout"},
                            {**valid, "result": bad_result}):
                with self.subTest(invalid=invalid):
                    path.write_text(report.canonical_json(invalid) + "\n", encoding="utf-8")
                    with self.assertRaises(ValueError):
                        report.load_rows(path, "trigger")

    def test_load_rows_rejects_missing_mixed_and_unplanned_trials(self):
        identity = {"revision": "rev", "skill_sha256": "skill", "suite_sha256": "suite"}
        valid = {**row("trigger", None), **identity, "plan": PLAN,
                 "prompt_sha256": report.digest("prompt")}
        with tempfile.TemporaryDirectory() as tmp, patch.object(report, "provenance", return_value=identity), \
                patch.object(report, "tasks", return_value=[("example", "prompt"), ("other", "other")]):
            path = Path(tmp) / "results.jsonl"
            path.write_text(report.canonical_json(valid) + "\n", encoding="utf-8")
            loaded, plan = report.load_rows(path, "trigger")
            self.assertEqual(plan, PLAN)
            self.assertEqual(len(loaded), 1)
            invalid_rows = (
                [{k: v for k, v in valid.items() if k != "plan"}],
                [{**valid, "trial": 2}],
                [valid, {**valid, "trial": 2, "plan": {"case_ids": ["example"], "repeat": 2}}],
                [{**valid, "plan": {"case_ids": ["other"], "repeat": 1}}],
            )
            for rows in invalid_rows:
                with self.subTest(rows=rows):
                    path.write_text("".join(report.canonical_json(r) + "\n" for r in rows), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        report.load_rows(path, "trigger")


if __name__ == "__main__":
    unittest.main()
