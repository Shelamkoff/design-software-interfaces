"""Test the adapter transport without claiming to run a model."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "skill_eval_runner", Path(__file__).resolve().parents[1] / "evals" / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class EvaluationTransportTests(unittest.TestCase):
    def test_case_uses_fixture_but_not_rubric(self):
        tasks = dict(runner.tasks("skill"))
        self.assertIn("class Catalog", tasks["code-F01"])
        self.assertNotIn("Identify that the generator", tasks["code-F01"])
        self.assertNotEqual(tasks["code-F01"], tasks["code-F02"])
        self.assertEqual(dict(runner.tasks("baseline")), tasks)

    def test_trigger_prompt_has_no_expected_label(self):
        for prompt in dict(runner.tasks("trigger")).values():
            self.assertNotIn("should_trigger", prompt)

    def test_isolated_skill_and_baseline(self):
        probe = """import json, pathlib, sys
p = json.load(sys.stdin)
assert set(p) == {'arm', 'prompt', 'skill_path'}
assert not pathlib.Path('evals').exists()
if p['arm'] == 'baseline':
    assert p['skill_path'] is None and not list(pathlib.Path('.').iterdir())
else:
    path = pathlib.Path(p['skill_path'])
    assert (path / 'SKILL.md').is_file() and not (path / 'evals').exists()
print(json.dumps({'answer':'transport only', 'model':'test-adapter', 'invoked':None}))
"""
        for arm in ("baseline", "skill", "trigger"):
            with self.subTest(arm=arm):
                result = runner.run_one(arm, "test prompt", [sys.executable, "-c", probe], 15)
                self.assertIsNone(result["invoked"])
                self.assertEqual(result["model"], "test-adapter")

    def test_invocation_claim_requires_evidence(self):
        probe = "import json; print(json.dumps({'answer':'x','model':'fake','invoked':True}))"
        with self.assertRaisesRegex(ValueError, "trace evidence"):
            runner.run_one("trigger", "test", [sys.executable, "-c", probe], 15)

    def test_adapter_error_is_not_answer(self):
        with self.assertRaisesRegex(RuntimeError, "exited 2"):
            runner.run_one("baseline", "test", [sys.executable, "-c", "raise SystemExit(2)"], 15)


if __name__ == "__main__":
    unittest.main()
