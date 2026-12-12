"""Exercise the platform's native installer in a temporary directory."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"

WINDOWS = os.name == "nt"
SHELL = shutil.which("powershell.exe" if WINDOWS else "bash")
SKILL = ROOT / "skills" / "specforge"
VERSION = (SKILL / "scripts" / "VERSION").read_text(encoding="ascii").strip()


class PluginTests(unittest.TestCase):
    def test_marketplace_loads_the_versioned_skill(self):
        manifests = ROOT / ".claude-plugin"
        plugin = json.loads((manifests / "plugin.json").read_text(encoding="utf-8"))
        marketplace = json.loads((manifests / "marketplace.json").read_text(encoding="utf-8"))
        entry = next(item for item in marketplace["plugins"] if item["name"] == SKILL.name)
        self.assertEqual(plugin["name"], entry["name"])
        self.assertEqual(plugin["version"], VERSION)
        self.assertEqual((ROOT / entry["source"] / plugin["skills"]).resolve(), SKILL)
        self.assertTrue((SKILL / "SKILL.md").is_file())


@unittest.skipUnless(SHELL, "Native installer shell unavailable")
class InstallerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.project = self.tmp / "project with spaces"
        self.project.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def run_install(self, *args, check: bool = True):
        env = {**os.environ, "NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"}
        if WINDOWS:
            # Windows PowerShell derives $HOME from the profile. Always isolate writes with -Project.
            options = {"--uninstall": "-Uninstall", "--dry-run": "-DryRun", "--version": "-Version"}
            command = [SHELL, "-NoProfile", "-NonInteractive", "-File", str(ROOT / "install.ps1")]
            if "--project" in args:
                options["--project"] = "-Project"
            else:
                command.extend(["-Project", str(self.home)])
            command.extend(options.get(arg, arg) for arg in args)
        else:
            env["HOME"] = str(self.home)
            command = [SHELL, str(ROOT / "install.sh"), *args]
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=False,
        )
        if check and result.returncode != 0:
            self.fail(f"{command} failed:\n{result.stdout}\n{result.stderr}")
        return result

    def skill_dir(self, base: Path) -> Path:
        return base / ".claude" / "skills" / "specforge"

    def test_install_and_uninstall(self):
        self.run_install()

        installed = self.skill_dir(self.home)
        self.assertTrue((installed / "SKILL.md").is_file())
        self.assertTrue((installed / "scripts" / "scan_context.py").is_file())
        self.assertTrue((installed / "scripts" / "verify_spec.py").is_file())
        for template in ("zero_doc_spec.md", "wiki_grounded_spec.md", "autonomous_goal.md"):
            self.assertTrue((installed / "templates" / template).is_file())
        self.assertTrue((self.home / ".codex" / "skills" / "specforge" / "SKILL.md").is_file())
        self.assertTrue((self.home / ".agents" / "skills" / "specforge" / "SKILL.md").is_file())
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
        self.assertFalse((self.home / ".agents" / "skills" / "specforge").exists())

    def test_installed_versions_match(self):
        self.assertRegex(VERSION, r"^\d+\.\d+\.\d+$")
        self.assertEqual(self.run_install("--version").stdout.strip(), f"specforge {VERSION}")
        self.run_install("--project", str(self.project))
        scripts = self.project / ".agents" / "skills" / "specforge" / "scripts"
        for tool in ("scan_context", "verify_spec"):
            output = subprocess.check_output([sys.executable, scripts / f"{tool}.py", "--version"], text=True)
            self.assertEqual(output.strip(), f"specforge {tool} {VERSION}")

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
        self.assertEqual(list(self.home.iterdir()), [])

    def test_bad_project_exits_one(self):
        result = self.run_install("--project", str(self.tmp / "missing"), check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not exist", result.stdout + result.stderr)

    def test_unknown_option_is_rejected(self):
        result = self.run_install("--bogus", check=False)
        self.assertEqual(result.returncode, 1 if WINDOWS else 2)


if __name__ == "__main__":
    unittest.main()
