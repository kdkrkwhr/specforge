"""End-to-end checks for install.sh (skipped on Windows where bash is not the default shell)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"

BASH = shutil.which("bash")
INSTALL_SH = ROOT / "install.sh"


@unittest.skipUnless(BASH and os.name != "nt", "install.sh requires bash (not exercised on Windows)")
class InstallShTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.project = self.tmp / "project"
        self.project.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def run_install(self, *args, check: bool = True):
        result = subprocess.run(
            [BASH, str(INSTALL_SH), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "HOME": str(self.home), "NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"},
            check=False,
        )
        if check and result.returncode != 0:
            self.fail(f"install.sh {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
        return result

    def skill_dir(self, base: Path) -> Path:
        return base / ".claude" / "skills" / "specforge"

    def test_global_install_and_uninstall(self):
        self.run_install()

        installed = self.skill_dir(self.home)
        self.assertTrue((installed / "SKILL.md").is_file())
        self.assertTrue((installed / "scripts" / "scan_context.py").is_file())
        self.assertTrue((installed / "scripts" / "verify_spec.py").is_file())
        for template in ("zero_doc_spec.md", "wiki_grounded_spec.md", "autonomous_goal.md"):
            self.assertTrue((installed / "templates" / template).is_file())
        self.assertTrue((self.home / ".codex" / "skills" / "specforge" / "SKILL.md").is_file())
        self.assertFalse((installed / "scripts" / "__pycache__").exists())

        # The installed scanner must actually run.
        smoke = subprocess.run(
            [sys.executable, str(installed / "scripts" / "scan_context.py"), "--target", str(FIXTURES / "zero_doc_py"), "--format", "json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(smoke.returncode, 0, smoke.stderr)

        self.run_install("--uninstall")
        self.assertFalse(installed.exists())
        self.assertFalse((self.home / ".codex" / "skills" / "specforge").exists())

    def test_project_install_writes_cursor_rule(self):
        self.run_install("--project", str(self.project))

        self.assertTrue(self.skill_dir(self.project).is_dir())
        self.assertTrue((self.project / ".codex" / "skills" / "specforge" / "scripts" / "verify_spec.py").is_file())
        rule = self.project / ".cursor" / "rules" / "specforge.mdc"
        self.assertTrue(rule.is_file())
        text = rule.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertIn("description:", text)
        self.assertIn("alwaysApply: false", text)
        self.assertIn("scan_context.py", text)
        self.assertNotIn("\ufeff", text, "the .mdc rule must be written without a BOM")

        self.run_install("--project", str(self.project), "--uninstall")
        self.assertFalse(self.skill_dir(self.project).exists())
        self.assertFalse(rule.exists())

    def test_reinstall_replaces_previous_copy(self):
        self.run_install()
        stale = self.skill_dir(self.home) / "scripts" / "stale.py"
        stale.write_text("# leftover\n", encoding="utf-8")
        self.run_install()
        self.assertTrue((self.skill_dir(self.home) / "SKILL.md").is_file())
        self.assertFalse(stale.exists())

    def test_dry_run_writes_nothing(self):
        self.run_install("--dry-run")
        self.assertFalse((self.home / ".claude").exists())

    def test_bad_project_exits_one(self):
        result = self.run_install("--project", str(self.tmp / "missing"), check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not exist", result.stderr)

    def test_unknown_option_exits_two(self):
        result = self.run_install("--bogus", check=False)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
