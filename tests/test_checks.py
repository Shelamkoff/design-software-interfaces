"""Regression checks for the development validators themselves."""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_examples
import validate


class ProcessTests(unittest.TestCase):
    def test_runtime_stderr_fails_even_with_zero_exit(self):
        with self.assertRaisesRegex(RuntimeError, "Unexpected stderr"):
            check_examples.run(sys.executable, "-c", "import sys; print('warning', file=sys.stderr)",
                               clean_stderr=True)

    def test_nonfatal_compiler_diagnostic_remains_visible(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            output = check_examples.run(sys.executable, "-c",
                                        "import sys; print('ok'); print('diagnostic', file=sys.stderr)")
        self.assertEqual(output, "ok\n")
        self.assertEqual(stderr.getvalue(), "diagnostic\n")

    def test_nonzero_exit_fails(self):
        with self.assertRaisesRegex(RuntimeError, "Command failed"):
            check_examples.run(sys.executable, "-c", "raise SystemExit(1)")

    def test_supported_version_boundaries(self):
        for name, version, expected in (("node", (21, 9), False), ("node", (22, 0), True),
                                        ("tsc", (4, 9), False), ("tsc", (5, 0), True),
                                        ("tsc", (6, 0), True), ("kotlinc", (1, 8), False),
                                        ("kotlinc", (1, 9), True), ("kotlinc", (2, 0), True)):
            with self.subTest(name=name, version=version):
                self.assertEqual(check_examples.supported_version(name, version), expected)


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / "skills" / "test-skill"
        (self.skill / "agents").mkdir(parents=True)
        (self.skill / "assets").mkdir()
        (self.skill / "assets" / "icon.svg").write_text("<svg/>", encoding="utf-8")
        (self.root / "LICENSE").write_text("test", encoding="utf-8")
        (self.skill / "LICENSE").write_text("test", encoding="utf-8")
        self.source = "---\nname: test-skill\ndescription: Test skill\n---\n# Instructions\n"
        self.agent = ("interface:\n  display_name: Test Skill\n  short_description: Test description\n"
                      "  default_prompt: Test prompt\n  icon_small: assets/icon.svg\n"
                      "  icon_large: assets/icon.svg\npolicy:\n  allow_implicit_invocation: true\n")
        self.write()
        for name, value in (("ROOT", self.root), ("SKILL", self.skill)):
            patcher = patch.object(validate, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self):
        (self.skill / "SKILL.md").write_text(self.source, encoding="utf-8")
        (self.skill / "agents" / "openai.yaml").write_text(self.agent, encoding="utf-8")

    def test_valid_metadata(self):
        validate.validate_metadata()

    def test_duplicate_yaml_key(self):
        self.source = self.source.replace("name: test-skill", "name: wrong\nname: test-skill")
        self.write()
        with self.assertRaisesRegex(ValueError, "Duplicate YAML key"):
            validate.validate_metadata()

    def test_blank_description(self):
        self.source = self.source.replace("description: Test skill", "description: '   '")
        self.write()
        with self.assertRaisesRegex(ValueError, "Invalid description length"):
            validate.validate_metadata()

    def test_empty_body(self):
        self.source = self.source.replace("# Instructions\n", "")
        self.write()
        with self.assertRaisesRegex(ValueError, "Empty skill body"):
            validate.validate_metadata()

    def test_icon_traversal_rejected(self):
        (self.skill.parent / "outside.svg").write_text("<svg/>", encoding="utf-8")
        self.agent = self.agent.replace("icon_small: assets/icon.svg", "icon_small: ../outside.svg")
        self.write()
        with self.assertRaisesRegex(ValueError, "Unsafe agent icon"):
            validate.validate_metadata()

    def test_missing_agent_display_name(self):
        self.agent = self.agent.replace("  display_name: Test Skill\n", "")
        self.write()
        with self.assertRaisesRegex(ValueError, "Invalid agent interface: display_name"):
            validate.validate_metadata()


if __name__ == "__main__":
    unittest.main()
