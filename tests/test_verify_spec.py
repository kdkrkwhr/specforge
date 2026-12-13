"""Tests for scripts/verify_spec.py (standard library only)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "specforge" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import verify_spec  # noqa: E402


GOOD_SPEC = """# Task Specification: Add refunds

## 1. Objective

Add a refund operation to the ledger service so an operator can reverse a transfer.

## 2. Assumptions & Unknowns

- ASSUMPTION-1: refunds are full-amount only (no partial refunds).

## 3. Scope

### In scope

- Refund a transfer that has not been settled.

### Out of scope

- Partial refunds.
- UI changes.

## 4. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | add `refund()` |
| `src/ledger/models.py` | MODIFY | add refund reason field |
| `[NEW] tests/test_refund.py` | CREATE | cover refund rules |

## 5. Guardrails

- Never hand-edit lockfiles; regenerate them with the package manager.

## 6. Verification

```bash
python -m unittest discover -s tests -v
```

## 7. Done Criteria

- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] refunding an unknown transfer raises `ValueError`.
- [ ] a refunded transfer cannot be refunded twice.
"""


class VerifySpecTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.target = self.tmp / "project"
        (self.target / "src" / "ledger").mkdir(parents=True)
        (self.target / "tests").mkdir()
        (self.target / "src" / "ledger" / "service.py").write_text("def transfer(): ...\n", encoding="utf-8")
        (self.target / "src" / "ledger" / "models.py").write_text("class Entry: ...\n", encoding="utf-8")
        (self.target / "tests" / "test_service.py").write_text("import unittest\n", encoding="utf-8")
        (self.target / "AGENTS.md").write_text("# Rules\n\n- Keep it simple.\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def write_spec(self, content: str, name: str = "spec.md") -> Path:
        path = self.tmp / name
        path.write_text(content, encoding="utf-8")
        return path

    def run_checks(self, content: str, strict: bool = False):
        spec = self.write_spec(content)
        text = verify_spec.read_text(spec)
        checks = verify_spec.run_checks(spec, self.target, text)
        summary = verify_spec.summarize(checks, strict)
        return {check["id"]: check for check in checks}, summary

    def test_good_spec_passes(self):
        checks, summary = self.run_checks(GOOD_SPEC)
        self.assertTrue(summary["passed"], checks)
        self.assertEqual(summary["error_count"], 0)
        self.assertEqual(checks["path-existence"]["status"], "pass")
        self.assertEqual(checks["done-criteria"]["status"], "pass")
        self.assertEqual(checks["verification-commands"]["status"], "pass")

    def test_missing_path_is_an_error(self):
        spec = GOOD_SPEC.replace("`src/ledger/models.py`", "`src/ledger/nonexistent.py`")
        checks, summary = self.run_checks(spec)
        self.assertFalse(summary["passed"])
        self.assertEqual(checks["path-existence"]["status"], "fail")
        self.assertIn("nonexistent.py", " ".join(checks["path-existence"]["details"]))

    def test_unity_prefix_is_a_folder_even_when_it_is_also_a_command(self):
        for name in ("unity/Assets/Missing.cs", "Unity/Assets/My Scripts/Missing.cs",
                     r"unity\Assets\Missing.cs:32", "go/pkg/missing.go:10-12"):
            with self.subTest(name=name):
                checks, summary = self.run_checks(GOOD_SPEC + f"\nEdit `{name}`.", strict=True)
                self.assertFalse(summary["passed"])
                self.assertEqual(checks["path-existence"]["status"], "fail")

    def test_source_citations_resolve_against_real_files(self):
        text = "`src/ledger/service.py:1`, `src/ledger/models.py:1-2`, `src/ledger/models.py#L1`"
        result = verify_spec.check_paths(text, self.target, self.tmp)
        self.assertEqual(result["status"], "pass", result)
        self.assertEqual(result["metrics"]["checked"], 3)
        self.assertEqual(verify_spec.check_paths("`src/ledger/missing.py:13`", self.target, self.tmp)["status"], "fail")

    def test_unity_batch_commands_do_not_count_as_paths(self):
        for cmd in ("Unity -batchmode -projectPath .", "Unity.exe -batchmode -quit",
                    "& $env:UNITY_EDITOR -batchmode -nographics -projectPath unity",
                    '"$UNITY_EDITOR" -batchmode -projectPath "My Game"'):
            with self.subTest(cmd=cmd):
                self.assertEqual(verify_spec.check_verification_commands(cmd)["status"], "pass")
                self.assertEqual(list(verify_spec.path_references(f"`{cmd}`")), [])
        for prose in ("we use Unity -batchmode", "Unity is installed", "& $env:UNITY_EDITOR"):
            self.assertEqual(verify_spec.check_verification_commands(prose)["status"], "fail")

    def test_unity_package_lock_is_protected(self):
        path = "`unity/Packages/packages-lock.json`"
        self.assertEqual(verify_spec.check_protected_files("Modify " + path)["status"], "fail")
        self.assertEqual(verify_spec.check_protected_files("Never edit " + path)["status"], "pass")

    def test_international_paths_and_commands(self):
        names = ("Web App/src/client.ts", "工具/設定", "café/écriture.py", "데이터/표 1.csv")
        for name in names:
            with self.subTest(name=name):
                ref = f"`{name}`"
                self.assertEqual(verify_spec.check_paths(ref, self.target, self.tmp)["status"], "fail")
                file = self.target / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
                self.assertEqual(verify_spec.check_paths(ref, self.target, self.tmp)["status"], "pass")
        for command in ("node --test", "go test ./...", "npm test", "cargo test", "mvn -q test",
                        "./gradlew test", "dotnet build", "python -m unittest discover -s test -v"):
            with self.subTest(command=command):
                self.assertEqual(verify_spec.check_verification_commands(command)["status"], "pass")
                self.assertEqual(list(verify_spec.path_references(f"`{command}`")), [])

    def test_new_file_marker_is_exempt(self):
        checks, summary = self.run_checks(GOOD_SPEC)
        self.assertEqual(checks["path-existence"]["status"], "pass")
        self.assertGreaterEqual(checks["path-existence"]["metrics"]["new_marked"], 1)

    def test_new_marker_only_applies_to_the_declared_path(self):
        for line in (
            "Edit `src/ledger/services.py` and add `[NEW] tests/test_extra.py`.",
            "Create `tests/test_extra.py` using `src/ledger/services.py`.",
            "[NEW] `tests/test_extra.py` checks `src/ledger/services.py`.",
            "| `tests/test_extra.py` | CREATE [NEW] | exercise `src/ledger/services.py` |",
        ):
            with self.subTest(line=line):
                checks, summary = self.run_checks(GOOD_SPEC + "\n" + line, strict=True)
                self.assertFalse(summary["passed"])
                finding = checks["path-existence"]
                self.assertEqual(finding["metrics"]["missing"], 1)
                self.assertIn("src/ledger/services.py", finding["details"][0])

    def test_paths_resolve_only_in_target(self):
        external = self.tmp / "docs"
        external.mkdir()
        (self.tmp / "outside.py").touch()
        (external / "local.py").touch()
        for path in ("outside.py", "local.py", "../outside.py"):
            with self.subTest(path=path):
                text = GOOD_SPEC + f"\nEdit `{path}`.\n"
                spec = self.write_spec(text, "docs/work.md")
                checks = verify_spec.run_checks(spec, self.target, text)
                self.assertFalse(verify_spec.summarize(checks, strict=True)["passed"])

    def test_new_declaration_applies_to_later_references(self):
        text = GOOD_SPEC + "\nRead `tests/test_refund.py` after the change.\n"
        _, summary = self.run_checks(text, strict=True)
        self.assertTrue(summary["passed"])

    def test_new_files_section_is_exempt(self):
        spec = GOOD_SPEC.replace("| `[NEW] tests/test_refund.py` | CREATE | cover refund rules |", "| `tests/test_refund.py` | CREATE | cover refund rules |")
        checks, summary = self.run_checks(spec)
        self.assertEqual(checks["path-existence"]["status"], "pass", checks["path-existence"]["details"])

    def test_protected_file_edit_is_an_error(self):
        spec = GOOD_SPEC.replace(
            "- Never hand-edit lockfiles; regenerate them with the package manager.",
            "- Open `package-lock.json` and update the resolved version entry.",
        )
        checks, summary = self.run_checks(spec)
        self.assertFalse(summary["passed"])
        self.assertEqual(checks["protected-files"]["status"], "fail")

    def test_protected_file_with_negation_is_safe(self):
        spec = GOOD_SPEC.replace(
            "- Never hand-edit lockfiles; regenerate them with the package manager.",
            "- Never edit `package-lock.json` or `*.prefab` files directly.",
        )
        checks, _ = self.run_checks(spec)
        self.assertEqual(checks["protected-files"]["status"], "pass")

    def test_unchanged_wording_is_not_a_violation(self):
        spec = GOOD_SPEC.replace(
            "- Never hand-edit lockfiles; regenerate them with the package manager.",
            "- This task makes no changes to package-lock.json and leaves it unchanged.",
        )
        checks, _ = self.run_checks(spec)
        self.assertEqual(checks["protected-files"]["status"], "pass", checks["protected-files"]["details"])

    def test_missing_done_criteria_fails(self):
        spec = GOOD_SPEC.split("## 7. Done Criteria")[0]
        checks, summary = self.run_checks(spec)
        self.assertFalse(summary["passed"])
        self.assertEqual(checks["done-criteria"]["status"], "fail")

    def test_empty_done_criteria_fails(self):
        spec = GOOD_SPEC.split("## 7. Done Criteria")[0] + "## 7. Done Criteria\n\n"
        checks, summary = self.run_checks(spec)
        self.assertEqual(checks["done-criteria"]["status"], "fail")

    def test_missing_verification_command_fails(self):
        spec = GOOD_SPEC.replace("python -m unittest discover -s tests -v", "run the tests somehow")
        checks, summary = self.run_checks(spec)
        self.assertEqual(checks["verification-commands"]["status"], "fail")
        self.assertFalse(summary["passed"])

    def test_mentions_are_not_commands(self):
        for mention in ("we do not use pytest", "pytest is installed", "pytest.ini", "# npm test"):
            with self.subTest(mention=mention):
                text = GOOD_SPEC.replace("python -m unittest discover -s tests -v", mention)
                checks, _ = self.run_checks(text, strict=True)
                self.assertEqual(checks["verification-commands"]["status"], "fail")
        for mention in ("We use `pytest`.", "Never run `pytest -q`.", "This project uses pytest."):
            with self.subTest(mention=mention):
                self.assertEqual(verify_spec.check_verification_commands(mention)["status"], "fail")

    def test_inline_fenced_and_standalone_commands(self):
        for text in ("Run `pytest` now.", "```sh\n$ pytest -q\n```", "npm test", "./gradlew test"):
            with self.subTest(text=text):
                self.assertEqual(verify_spec.check_verification_commands(text)["status"], "pass")

    def test_vague_terms_warn_and_strict_fails(self):
        spec = GOOD_SPEC.replace("Add a refund operation", "적절히 Add a refund operation")
        checks, summary = self.run_checks(spec)
        self.assertEqual(checks["vagueness"]["status"], "warn")
        self.assertTrue(summary["passed"], "warnings must not fail a non-strict run")
        _, strict_summary = self.run_checks(spec, strict=True)
        self.assertFalse(strict_summary["passed"])

    def test_placeholders_warn(self):
        spec = GOOD_SPEC.replace("Add a refund operation", "Add a refund operation for {{CUSTOMER}}")
        checks, _ = self.run_checks(spec)
        self.assertEqual(checks["placeholders"]["status"], "warn")

    def test_structure_warns_on_missing_sections(self):
        spec = "# Spec\n\n## 7. Done Criteria\n\n- [ ] it works.\n\n```bash\npython -m unittest\n```\n"
        checks, _ = self.run_checks(spec)
        self.assertEqual(checks["structure"]["status"], "warn")
        self.assertIn("Objective", " ".join(checks["structure"]["details"]))

    def test_absolute_and_generated_paths_are_not_hallucinations(self):
        spec = GOOD_SPEC + "\nSee `/usr/local/bin/tool`, `C:/Tools/tool.exe`, and `dist/bundle.js`.\n"
        checks, _ = self.run_checks(spec)
        self.assertEqual(checks["path-existence"]["status"], "pass", checks["path-existence"]["details"])

    def test_markdown_and_json_rendering(self):
        spec = self.write_spec(GOOD_SPEC)
        text = verify_spec.read_text(spec)
        checks = verify_spec.run_checks(spec, self.target, text)
        summary = verify_spec.summarize(checks, False)
        markdown = verify_spec.render_markdown(spec, self.target, checks, summary)
        self.assertIn("specforge verification — PASS", markdown)
        self.assertIn("| Check | Status | Summary |", markdown)
        payload = json.dumps({"checks": checks}, ensure_ascii=False)
        self.assertIn("path-existence", payload)


class VerifySpecCliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.target = self.tmp / "project"
        (self.target / "src" / "ledger").mkdir(parents=True)
        (self.target / "src" / "ledger" / "service.py").write_text("def transfer(): ...\n", encoding="utf-8")
        (self.target / "src" / "ledger" / "models.py").write_text("class Entry: ...\n", encoding="utf-8")
        (self.target / "tests").mkdir()
        (self.target / "tests" / "test_service.py").write_text("import unittest\n", encoding="utf-8")
        (self.target / "AGENTS.md").write_text("# Rules\n\n- Keep it simple.\n", encoding="utf-8")
        self.spec = self.tmp / "spec.md"
        self.spec.write_text(GOOD_SPEC, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "verify_spec.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            check=False,
        )

    def test_pass_exit_code_zero_json(self):
        result = self.run_cli("--spec", str(self.spec), "--target", str(self.target), "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["verdict"], "PASS")

    def test_strict_failure_exit_code_one(self):
        self.spec.write_text(GOOD_SPEC.replace("Add a refund", "적절히 add a refund"), encoding="utf-8")
        result = self.run_cli("--spec", str(self.spec), "--target", str(self.target), "--strict")
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL", result.stdout)

    def test_missing_spec_exits_two(self):
        result = self.run_cli("--spec", str(self.tmp / "nope.md"), "--target", str(self.target))
        self.assertEqual(result.returncode, 2)

    def test_missing_target_exits_two(self):
        result = self.run_cli("--spec", str(self.spec), "--target", str(self.tmp / "nope"))
        self.assertEqual(result.returncode, 2)

    def test_help_exits_zero(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--strict", result.stdout)


if __name__ == "__main__":
    unittest.main()
