"""Test the adapter transport without claiming to run a model."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import time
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

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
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
print(json.dumps({'answer':'transport only', 'model':'test-adapter', 'agent':'fake',
                  'agent_version':'1', 'settings':{}, 'invoked':None}))
"""
        for arm in ("baseline", "skill", "trigger"):
            with self.subTest(arm=arm):
                result = runner.run_one(arm, "test prompt", [sys.executable, "-c", probe], 15)
                self.assertIsNone(result["invoked"])
                self.assertEqual(result["model"], "test-adapter")

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_invocation_claim_requires_evidence(self):
        probe = ("import json; print(json.dumps({'answer':'x','model':'fake','agent':'fake',"
                 "'agent_version':'1','settings':{},'invoked':True}))")
        with self.assertRaisesRegex(ValueError, "trace evidence"):
            runner.run_one("trigger", "test", [sys.executable, "-c", probe], 15)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_adapter_error_is_not_answer(self):
        with self.assertRaisesRegex(RuntimeError, "exited 2"):
            runner.run_one("baseline", "test", [sys.executable, "-c", "raise SystemExit(2)"], 15)


    def test_strict_json_rejects_nonfinite_numbers(self):
        for value in ("NaN", "Infinity", "-Infinity", "1e999"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                runner.parse_json('{"latency":' + value + '}')

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_adapter_rejects_wrong_arm_invocation(self):
        probe = ("import json; print(json.dumps({'answer':'x','model':'fake','agent':'fake',"
                 "'agent_version':'1','settings':{},'invoked':True,'invocation_evidence':'trace'}))")
        with self.assertRaisesRegex(ValueError, "contradicts evaluation arm"):
            runner.run_one("baseline", "test", [sys.executable, "-c", probe], 15)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_timeout_stops_child_with_inherited_pipes(self):
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = Path(tmp) / "child-completed"
            child = ("import pathlib,sys,time; time.sleep(1.5);"
                     " pathlib.Path(sys.argv[1]).write_text('unexpected')")
            parent = ("import subprocess,sys,time;"
                      " subprocess.Popen([sys.executable,'-c',sys.argv[1],sys.argv[2]]);"
                      " time.sleep(20)")
            with self.assertRaises(subprocess.TimeoutExpired):
                runner.run_one("baseline", "test",
                               [sys.executable, "-c", parent, child, str(sentinel)], 0.4)
            time.sleep(1.7)
            self.assertFalse(sentinel.exists())

    def test_canonical_digest_is_order_independent(self):
        self.assertEqual(runner.digest({"b": 1, "a": 2}), runner.digest({"a": 2, "b": 1}))
        self.assertNotEqual(runner.digest("one"), runner.digest("two"))


if __name__ == "__main__":
    unittest.main()
