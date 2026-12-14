"""Test the adapter transport without claiming to run a model."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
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
    def test_adapter_preserves_ordered_reads_and_usage(self):
        probe = """import json
reads = [{'path':'SKILL.md'},
         {'path':'references/component-contracts.md','start_line':23,'end_line':38},
         {'path':'references/component-contracts.md','start_line':47,'end_line':60}]
print(json.dumps({'answer':'transport only', 'model':'fake', 'agent':'fake',
                  'agent_version':'1', 'settings':{}, 'invoked':True,
                  'invocation_evidence':'test trace', 'read_paths':reads,
                  'usage':{'input_tokens':1400,'cached_input_tokens':900,
                           'output_tokens':117,'model_requests':2}}))
"""
        result = runner.run_one("skill", "test", [sys.executable, "-c", probe], 15)
        self.assertEqual(result["read_paths"], [
            {"path": "SKILL.md"},
            {"path": "references/component-contracts.md", "start_line": 23, "end_line": 38},
            {"path": "references/component-contracts.md", "start_line": 47, "end_line": 60},
        ])
        self.assertEqual(result["usage"], {"input_tokens": 1400, "cached_input_tokens": 900,
                                           "output_tokens": 117, "model_requests": 2})

    def test_read_range_includes_last_real_line_but_not_one_more(self):
        size = len((runner.SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines())
        read = {"path": "SKILL.md", "start_line": size, "end_line": size}
        runner.validate_read_paths("skill", [read])
        with self.assertRaisesRegex(ValueError, "line range"):
            runner.validate_read_paths("skill", [read | {"end_line": size + 1}])

    def test_invalid_context_observations_are_rejected(self):
        valid = {"answer": "test", "model": "fake", "agent": "fake",
                 "agent_version": "1", "settings": {}, "invoked": None}
        for arm, invalid in (
                ("skill", {"read_paths": [{"path": "../SKILL.md"}]}),
                ("skill", {"read_paths": [{"path": "/tmp/SKILL.md"}]}),
                ("skill", {"read_paths": [{"path": "references/missing.md"}]}),
                ("skill", {"read_paths": [{"path": "SKILL.md", "start_line": 1}]}),
                ("skill", {"read_paths": [{"path": "SKILL.md", "start_line": 9, "end_line": 8}]}),
                ("baseline", {"read_paths": [{"path": "SKILL.md"}]}),
                ("skill", {"usage": {"input_tokens": True}}),
                ("skill", {"usage": {"output_tokens": -1}}),
                ("skill", {"usage": {"input_tokens": 5, "cached_input_tokens": 6}})):
            with self.subTest(arm=arm, invalid=invalid), self.assertRaises(ValueError):
                runner.normalize_adapter_result(arm, valid | invalid)
        self.assertNotIn("read_paths", runner.normalize_adapter_result("trigger", valid))
        observed = runner.normalize_adapter_result("trigger", valid | {"read_paths": []})
        self.assertEqual(observed["read_paths"], [])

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

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_adapter_rejects_lone_surrogate_before_writing(self):
        probe = ("import json; print(json.dumps({'answer':chr(0xd800),'model':'fake',"
                 "'agent':'fake','agent_version':'1','settings':{},'invoked':None}))")
        with self.assertRaises(UnicodeEncodeError) as caught:
            runner.run_one("trigger", "test", [sys.executable, "-c", probe], 15)
        self.assertEqual(runner.safe_error(caught.exception, "adapter"), "adapter: invalid Unicode")

    def test_adapter_error_does_not_expose_duplicate_key(self):
        with self.assertRaises(ValueError) as caught:
            runner.parse_json('{"private-token": 1, "private-token": 2}')
        message = runner.safe_error(caught.exception, "adapter")
        self.assertEqual(message, "adapter: invalid data")
        self.assertNotIn("private-token", message)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_main_records_bad_adapter_rows_and_continues(self):
        probe = """import json, sys
p = json.load(sys.stdin)["prompt"]
if p == "duplicate":
    print('{"private-token":1,"private-token":2}')
else:
    print(json.dumps({"answer":chr(0xd800) if p == "unicode" else "ok",
                      "model":"fake","agent":"fake","agent_version":"1",
                      "settings":{},"invoked":None,"extra":"discard-me"}))
"""
        identity = {"revision": "rev", "skill_sha256": runner.skill_copy_digest(runner.SKILL),
                    "suite_sha256": "suite"}
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out.jsonl"
            argv = ["run.py", "--arm", "trigger", "--revision", "rev", "--output",
                    str(output), "--adapter", sys.executable, "-c", probe]
            with patch.object(sys, "argv", argv), patch.object(runner, "validate_evals"), \
                    patch.object(runner, "provenance", return_value=identity), \
                    patch.object(runner, "tasks", return_value=[
                        ("a", "duplicate"), ("b", "unicode"), ("c", "success")]):
                self.assertEqual(runner.main(), 1)
            raw = output.read_text(encoding="utf-8")
            rows = [runner.parse_json(line) for line in raw.splitlines()]
            self.assertEqual([r["status"] for r in rows], ["error", "error", "completed"])
            self.assertEqual([r["error"] for r in rows[:2]],
                             ["adapter: invalid data", "adapter: invalid Unicode"])
            self.assertNotIn("private-token", raw)
            self.assertNotIn("discard-me", raw)
            self.assertEqual(rows[-1]["result"]["answer"], "ok")
            self.assertTrue(all(r["plan"] == {"case_ids": ["a", "b", "c"], "repeat": 1}
                                for r in rows))

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_modified_installed_skill_is_rejected(self):
        probe = """import json, pathlib, sys
p = json.load(sys.stdin)
(pathlib.Path(p["skill_path"]) / "SKILL.md").write_text("changed", encoding="utf-8")
print(json.dumps({"answer":"x","model":"fake","agent":"fake","agent_version":"1",
                  "settings":{},"invoked":None}))
"""
        original = runner.skill_copy_digest(runner.SKILL)
        with self.assertRaisesRegex(ValueError, "Installed skill changed"):
            runner.run_one("skill", "test", [sys.executable, "-c", probe], 15,
                           expected_skill_sha256=original)
        self.assertEqual(runner.skill_copy_digest(runner.SKILL), original)

    @unittest.skipUnless(os.name == "posix", "POSIX process groups required")
    def test_skill_copy_must_match_recorded_hash_before_adapter(self):
        with self.assertRaisesRegex(ValueError, "differs from evaluation inputs"):
            runner.run_one("trigger", "test", [sys.executable, "-c", "raise SystemExit(9)"],
                           15, expected_skill_sha256="wrong")

    def test_optional_invocation_evidence_must_be_text(self):
        result = {"answer": "x", "model": "fake", "agent": "fake", "agent_version": "1",
                  "settings": {}, "invoked": None, "invocation_evidence": {"unexpected": "data"}}
        with self.assertRaisesRegex(ValueError, "optional evidence"):
            runner.normalize_adapter_result("trigger", result)
        result["invocation_evidence"] = "trace unavailable"
        self.assertIsNone(runner.normalize_adapter_result("trigger", result)["invoked"])

    def test_canonical_digest_is_order_independent(self):
        self.assertEqual(runner.digest({"b": 1, "a": 2}), runner.digest({"a": 2, "b": 1}))
        self.assertNotEqual(runner.digest("one"), runner.digest("two"))


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.skill = self.root / "skills" / "example"
        self.skill.mkdir(parents=True)
        (self.root / "evals" / "fixtures").mkdir(parents=True)
        (self.root / "tests").mkdir()
        self.skill_file = self.skill / "SKILL.md"
        self.skill_file.write_text("# Skill\n", encoding="utf-8")
        for path in ("evals/cases.json", "evals/triggers.json", "evals/run.py",
                     "evals/report.py", "tests/validate.py", "evals/fixtures/sample.php"):
            (self.root / path).write_text("test\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "core.autocrlf", "false")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        self.revision = self.git("rev-parse", "HEAD")
        for name, value in (("ROOT", self.root), ("SKILL", self.skill)):
            patcher = patch.object(runner, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def test_clean_commit_has_stable_hashes(self):
        identity = runner.provenance(self.revision)
        self.assertEqual(identity["revision"], self.revision)
        self.assertEqual(len(identity["skill_sha256"]), 64)
        self.assertEqual(identity, runner.provenance(self.revision))

    def test_incorrect_revision_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "exact HEAD"):
            runner.provenance("different")

    def test_hidden_local_change_is_rejected(self):
        self.git("update-index", "--assume-unchanged", "skills/example/SKILL.md")
        self.skill_file.write_text("# Different\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "committed blob"):
            runner.provenance(self.revision)

    def test_extra_skill_file_is_rejected(self):
        (self.skill / "untracked.md").write_text("not committed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "committed blob"):
            runner.provenance(self.revision)

    def test_rubric_edit_is_rejected(self):
        (self.root / "evals" / "cases.json").write_text("changed\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "committed blob"):
            runner.provenance(self.revision)


if __name__ == "__main__":
    unittest.main()
