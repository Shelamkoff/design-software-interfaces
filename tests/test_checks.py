"""Regression checks for the development validators themselves."""
from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_context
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
                                        ("tsc", (6, 0), True), ("tsc", (7, 0), True),
                                        ("tsc", (8, 0), False), ("kotlinc", (1, 8), False),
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
        self.source = ('---\nname: test-skill\ndescription: Test skill\n'
                       'metadata:\n  version: "1.0.0"\n---\n# Instructions\n')
        self.agent = ("interface:\n  display_name: Test Skill\n  short_description: Review API design and contracts\n"
                      "  default_prompt: Use $test-skill to review an API.\n  icon_small: assets/icon.svg\n"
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

    def test_missing_skill_version(self):
        self.source = self.source.replace('  version: "1.0.0"\n', '  author: Example\n')
        self.write()
        with self.assertRaisesRegex(ValueError, "Invalid or missing skill version"):
            validate.validate_metadata()

    def test_invalid_skill_versions(self):
        original = self.source
        for version in ("1", "1.2", "v1.2.3", "01.2.3", "1.02.3", "1.2.03", "1.2.3-beta"):
            with self.subTest(version=version):
                self.source = original.replace("1.0.0", version)
                self.write()
                with self.assertRaisesRegex(ValueError, "Invalid or missing skill version"):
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

    def test_long_single_line_exceeds_text_budget(self):
        self.source += " contract evidence outcome authority" * 1800 + "\n"
        self.write()
        with self.assertRaisesRegex(ValueError, "exceeds 8 KiB text budget"):
            validate.validate_metadata()

    def test_icon_traversal_rejected(self):
        (self.skill.parent / "outside.svg").write_text("<svg/>", encoding="utf-8")
        self.agent = self.agent.replace("icon_small: assets/icon.svg", "icon_small: ../outside.svg")
        self.write()
        with self.assertRaisesRegex(ValueError, "Unsafe agent icon"):
            validate.validate_metadata()

    def test_short_description_bounds(self):
        self.agent = self.agent.replace("Review API design and contracts", "Short")
        self.write()
        with self.assertRaisesRegex(ValueError, "short_description"):
            validate.validate_metadata()

    def test_default_prompt_requires_exact_skill_name(self):
        self.agent = self.agent.replace("$test-skill", "$test-skill-other")
        self.write()
        with self.assertRaisesRegex(ValueError, "default_prompt"):
            validate.validate_metadata()

    def test_explicit_only_policy_breaks_automatic_discovery(self):
        self.agent = self.agent.replace("allow_implicit_invocation: true", "allow_implicit_invocation: false")
        self.write()
        with self.assertRaisesRegex(ValueError, "implicit invocation enabled"):
            validate.validate_metadata()

    def test_product_restriction_not_in_portable_profile(self):
        self.agent += "  products: [codex]\n"
        self.write()
        with self.assertRaisesRegex(ValueError, "portable policy"):
            validate.validate_metadata()

    def test_invalid_brand_color(self):
        self.agent = self.agent.replace("policy:", "  brand_color: red\npolicy:")
        self.write()
        with self.assertRaisesRegex(ValueError, "brand_color"):
            validate.validate_metadata()

    def test_unknown_agent_fields(self):
        self.agent += "unknown: true\n"
        self.write()
        with self.assertRaisesRegex(ValueError, "Unexpected agent metadata field"):
            validate.validate_metadata()

    def test_missing_agent_display_name(self):
        self.agent = self.agent.replace("  display_name: Test Skill\n", "")
        self.write()
        with self.assertRaisesRegex(ValueError, "Invalid agent interface: display_name"):
            validate.validate_metadata()


class RoutingTests(unittest.TestCase):
    def test_missing_and_duplicate_routes_fail(self):
        source = (validate.SKILL / "SKILL.md").read_text(encoding="utf-8")
        first, second = [line for line in source.splitlines() if line.startswith("- [")][:2]
        with self.assertRaisesRegex(ValueError, "number of reference routes"):
            validate.validate_reference_routes(source.replace(first + "\n", ""))
        with self.assertRaisesRegex(ValueError, "Unexpected routing question"):
            validate.validate_reference_routes(source.replace(second, first))

    def test_route_with_extra_link_fails(self):
        source = (validate.SKILL / "SKILL.md").read_text(encoding="utf-8")
        first = next(line for line in source.splitlines() if line.startswith("- ["))
        with self.assertRaisesRegex(ValueError, "one link"):
            validate.validate_reference_routes(source.replace(first, first + " [extra](other.md)"))

    def test_link_outside_budgeted_routes_fails(self):
        source = (validate.SKILL / "SKILL.md").read_text(encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unbudgeted reference"):
            validate.validate_reference_routes(
                source + "\n[Example](references/worked-example.md#acceptance-cases)\n")

    def test_section_cost_includes_descendants_and_ignores_fenced_headings(self):
        section = "## Start\n### Child\n```text\n## Code\n```\n"
        source = "# Title\n" + section + "## Start\nLast\n"
        self.assertEqual(check_context.section_text(source, ""), source)
        self.assertEqual(check_context.section_text(source, "start"), section)
        self.assertEqual(check_context.section_text(source, "start-1"), "## Start\nLast\n")
        with self.assertRaisesRegex(ValueError, "Unknown section"):
            check_context.section_text(source, "code")

    def test_context_limit_is_inclusive(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(check_context.check("exact", 100, 100))
            self.assertFalse(check_context.check("oversize", 101, 100))

    def test_component_route_rejects_an_existing_wrong_anchor(self):
        source = (validate.SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("decision-tree", validate.heading_anchors(
            (validate.SKILL / "references" / "signatures.md").read_text(encoding="utf-8")))
        with self.assertRaisesRegex(ValueError, "Wrong first reference for Props"):
            validate.validate_reference_routes(source.replace(
                "(references/component-contracts.md#choose-observable-capabilities)",
                "(references/signatures.md#decision-tree)"))


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / "skills" / "test-skill"
        self.skill.mkdir(parents=True)
        (self.root / "evals").mkdir()
        (self.root / "evals" / "README.md").write_text("# Evals\n", encoding="utf-8")
        (self.root / "README.md").write_text("# Repository\n", encoding="utf-8")
        self.file = self.skill / "SKILL.md"
        for name, value in (("ROOT", self.root), ("SKILL", self.skill)):
            patcher = patch.object(validate, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, source):
        self.file.write_text(source, encoding="utf-8")

    def test_skill_cannot_link_to_repo_only_file(self):
        self.write("[Outside](../../README.md)\n")
        with self.assertRaisesRegex(ValueError, "escapes document boundary"):
            validate.validate_links()

    def test_reference_link_is_checked(self):
        self.write("[Missing][id]\n\n[id]: missing.md\n")
        with self.assertRaisesRegex(ValueError, "Broken local link"):
            validate.validate_links()

    def test_installed_reference_requires_a_section(self):
        self.bibliography("# Sources\n")
        self.write("[Sources](references/sources.md)\n")
        with self.assertRaisesRegex(ValueError, "Section link required"):
            validate.validate_links()

    def test_internal_reference_and_repo_link_pass(self):
        self.write("# Local\n\n[Local](#local)\n")
        (self.root / "README.md").write_text("[Skill](skills/test-skill/SKILL.md)\n", encoding="utf-8")
        self.assertEqual(validate.validate_links(), 2)

    def bibliography(self, source):
        path = self.skill / "references" / "sources.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return path

    def test_bibliography_accepts_references_and_nonconsecutive_ids(self):
        self.bibliography("# Sources\n\n## Contents\n\n[One](#s01) [Three](#s03)\n\n"
                          "## S01\n\nOne\n\n## S03\n\nThree\n")
        self.write("[First](references/sources.md#s01) and [Third][ref].\n\n"
                   "[ref]: references/sources.md#s03\n")
        self.assertEqual(validate.validate_sources(), 2)

    def test_bibliography_checks_only_index_links_for_discoverability(self):
        self.bibliography("# Sources\n\n## Contents\n\n[One](#s01)\n\n"
                          "## Overview\n\n[Three](#s03)\n\n## S01\n\nOne\n\n## S03\n\nThree\n")
        self.write("[One](references/sources.md#s01) [Three](references/sources.md#s03)\n")
        with self.assertRaisesRegex(ValueError, "Missing from source index: S03"):
            validate.validate_sources()

    def test_bibliography_requires_an_index(self):
        self.bibliography("# Sources\n\n## S01\n\nOne\n")
        self.write("[One](references/sources.md#s01)\n")
        with self.assertRaisesRegex(ValueError, "source index"):
            validate.validate_sources()

    def test_bibliography_toc_and_code_do_not_count_as_usage(self):
        self.bibliography("# Sources\n\n[One](#s01)\n\n## S01\n\nOne\n")
        self.write("S01 is mentioned.\n\n```text\n[One](references/sources.md#s01)\n```\n")
        with self.assertRaisesRegex(ValueError, "Unused sources: S01"):
            validate.validate_sources()

    def test_bibliography_rejects_duplicate_ids(self):
        self.bibliography("# Sources\n\n## S01\n\nOne\n\n## S01\n\nDuplicate\n")
        self.write("[One](references/sources.md#s01)\n")
        with self.assertRaisesRegex(ValueError, "duplicate source IDs"):
            validate.validate_sources()

    def test_bibliography_rejects_unknown_cited_id(self):
        self.bibliography("# Sources\n\n## S01\n\nOne\n")
        self.write("[Unknown](references/sources.md#s02)\n")
        with self.assertRaisesRegex(ValueError, "Unknown source ID: s02"):
            validate.validate_sources()

    def test_bibliography_repository_only_usage_is_insufficient(self):
        self.bibliography("# Sources\n\n## S01\n\nOne\n")
        self.write("# Skill\n")
        (self.root / "README.md").write_text(
            "[One](skills/test-skill/references/sources.md#s01)\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unused sources: S01"):
            validate.validate_sources()

    def test_portable_example_in_skill(self):
        self.write("~~~text\nread(limit) -> Chunk | End\n~~~\n")
        self.assertEqual(validate.validate_pseudocode(), 1)

    def test_installed_executable_or_empty_fence_fails(self):
        for fence in ("~~~python\npass\n~~~", "> ~~~js\n> test()\n> ~~~",
                      "~~~text\n~~~", "~~~\ntext\n~~~", "    indented\n"):
            with self.subTest(fence=fence):
                self.write(fence)
                with self.assertRaisesRegex(ValueError, "Expected nonempty text"):
                    validate.validate_pseudocode()

    def test_installed_marker_fails(self):
        self.write("<!-- example: probe -->\n~~~text\nread(limit)\n~~~\n")
        with self.assertRaisesRegex(ValueError, "Test marker"):
            validate.validate_pseudocode()

    def test_development_examples_are_separate(self):
        folder = self.root / "tests" / "examples"
        folder.mkdir(parents=True)
        (folder / "test.md").write_text("<!-- example: x -->\n~~~ts\nrun()\n~~~\n", encoding="utf-8")
        self.write("~~~text\nread(limit)\n~~~\n")
        self.assertEqual(validate.load_examples(), {"x": ("ts", "run()\n")})
        self.assertEqual(validate.validate_pseudocode(), 1)
        self.write("[test](../../tests/examples/test.md)\n")
        with self.assertRaises(ValueError):
            validate.validate_links()

    def test_unmarked_fence_attributes_fail(self):
        self.write("<!-- example: good -->\n~~~php\n<?php\n~~~\n\n"
                   "~~~php title=\"example\"\nnot php\n~~~\n")
        with self.assertRaisesRegex(ValueError, "Unmarked executable example"):
            validate.load_examples(self.skill)

    def test_marked_fence_with_alias_and_attributes(self):
        self.write("<!-- example: probe -->\n~~~typescript title=\"probe\"\nconst a = 1;\n~~~\n")
        self.assertEqual(validate.load_examples(self.skill), {"probe": ("ts", "const a = 1;\n")})

    def test_nested_executable_fence_requires_marker(self):
        self.write("<!-- example: good -->\n~~~php\n<?php\n~~~\n\n"
                   "> ~~~js\n> broken(\n> ~~~\n")
        with self.assertRaisesRegex(ValueError, "Unmarked executable example"):
            validate.load_examples(self.skill)

    def test_orphan_marker_fails(self):
        self.write("<!-- example: orphan -->\n~~~text\nnot executable\n~~~\n")
        with self.assertRaisesRegex(ValueError, "Unused example marker"):
            validate.load_examples(self.skill)

    def test_duplicate_json_keys_fail(self):
        path = self.root / "evals" / "test.json"
        path.write_text('{"should_trigger": false, "should_trigger": true}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            validate.read_json(path)

    def test_non_json_constant_fails(self):
        path = self.root / "evals" / "test.json"
        path.write_text('{"value": NaN}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Invalid JSON constant"):
            validate.read_json(path)

    def test_fixture_cannot_escape(self):
        with self.assertRaisesRegex(ValueError, "Invalid fixture path"):
            validate.resolve_fixture("../README.md")

    def test_fixture_must_be_under_fixtures(self):
        with self.assertRaisesRegex(ValueError, "Missing or external fixture"):
            validate.resolve_fixture("README.md")


class ExampleCompletionTests(unittest.TestCase):
    def test_missing_completion_marker_fails(self):
        with self.assertRaisesRegex(ValueError, "completion marker"):
            check_examples.require_completion("", "", "expected-marker")

    def test_completion_marker_preserves_expected_output(self):
        check_examples.require_completion("result\nmarker\n", "result\n", "marker")
        with self.assertRaises(ValueError):
            check_examples.require_completion("wrong\nmarker\n", "result\n", "marker")

    @unittest.skipUnless(shutil.which("php"), "PHP unavailable")
    def test_php_early_success_exit_fails(self):
        if int(check_examples.run(shutil.which("php"), "-r", "echo PHP_VERSION_ID;")) < 80100:
            self.skipTest("PHP 8.1+ required")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "completion marker"):
                check_examples.verify("stock", "php", "<?php\nexit(0);\n", Path(tmp))

    @unittest.skipUnless(shutil.which("node"), "Node unavailable")
    def test_javascript_early_success_exit_fails(self):
        try:
            check_examples.versioned_tool("node")
        except check_examples.MissingTool as error:
            self.skipTest(str(error))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "completion marker"):
                check_examples.verify("js-buffers", "javascript", "process.exit(0);\n", Path(tmp))


if __name__ == "__main__":
    unittest.main()
