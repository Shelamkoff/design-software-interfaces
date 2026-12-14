"""Regression tests for the committed-tree skill packager."""
import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from package_skill import build_archive


SKILL_NAME = "software-design-and-api-contract-review"


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.skill = self.repo / "skills" / SKILL_NAME
        self.skill.mkdir(parents=True)
        (self.skill / "references").mkdir()
        (self.skill / "SKILL.md").write_bytes(b"# committed\n")
        (self.skill / "LICENSE").write_bytes(b"license\n")
        (self.skill / "references" / "guide.md").write_bytes(b"guide\n")
        (self.repo / "README.md").write_bytes(b"repository only\n")
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        self.revision = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def test_archive_contains_exact_committed_skill_and_is_reproducible(self):
        (self.skill / "SKILL.md").write_bytes(b"uncommitted\n")
        (self.skill / "untracked.md").write_bytes(b"untracked\n")
        one, two = self.root / "one.zip", self.root / "two.zip"
        digest = build_archive(self.repo, self.revision, one)
        self.assertEqual(digest, build_archive(self.repo, self.revision, two))
        self.assertEqual(one.read_bytes(), two.read_bytes())
        self.assertEqual(digest, hashlib.sha256(one.read_bytes()).hexdigest())
        with ZipFile(one) as archive:
            self.assertEqual(archive.namelist(), [
                f"{SKILL_NAME}/LICENSE",
                f"{SKILL_NAME}/SKILL.md",
                f"{SKILL_NAME}/references/guide.md",
            ])
            self.assertEqual(archive.read(f"{SKILL_NAME}/SKILL.md"), b"# committed\n")

    def test_rename_keeps_the_directory_of_each_revision(self):
        self.git("mv", f"skills/{SKILL_NAME}", "skills/new-api-skill")
        self.git("commit", "-qm", "rename skill")
        renamed = self.git("rev-parse", "HEAD").strip()
        for revision, name in [(self.revision, SKILL_NAME), (renamed, "new-api-skill")]:
            with self.subTest(name=name):
                output = self.root / f"{name}.zip"
                build_archive(self.repo, revision, output)
                with ZipFile(output) as archive:
                    self.assertIn(f"{name}/SKILL.md", archive.namelist())
                    self.assertEqual({p.split("/")[0] for p in archive.namelist()}, {name})

    def test_ambiguous_distribution_fails(self):
        sibling = self.repo / "skills" / "another"
        sibling.mkdir()
        (sibling / "SKILL.md").write_text("# Another skill\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "extra skill")
        revision = self.git("rev-parse", "HEAD").strip()
        with self.assertRaisesRegex(ValueError, "one named skill"):
            build_archive(self.repo, revision, self.root / "bad.zip")

    def test_rejects_short_revision_and_existing_destination(self):
        output = self.root / "out.zip"
        with self.assertRaisesRegex(ValueError, "full Git commit"):
            build_archive(self.repo, "HEAD", output)
        self.assertFalse(output.exists())
        output.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            build_archive(self.repo, self.revision, output)
        self.assertEqual(output.read_bytes(), b"keep")

    def test_rejects_committed_symlink(self):
        target = self.skill / "escape"
        try:
            target.symlink_to("../../README.md")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks unavailable")
        self.git("add", ".")
        self.git("commit", "-qm", "symlink")
        revision = self.git("rev-parse", "HEAD").strip()
        output = self.root / "bad.zip"
        with self.assertRaisesRegex(ValueError, "Unsupported archive entry"):
            build_archive(self.repo, revision, output)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
