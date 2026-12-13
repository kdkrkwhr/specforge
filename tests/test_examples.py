"""The shipped examples must stay verifier-clean, or they teach the wrong shape."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "specforge" / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import verify_spec  # noqa: E402


class ExampleSpecTests(unittest.TestCase):
    """The examples in examples/ must stay verifier-clean, or they teach the wrong shape."""

    def verify(self, spec: Path, target: Path, strict: bool = True) -> dict:
        spec = spec.resolve()
        target = target.resolve()
        text = verify_spec.read_text(spec)
        checks = verify_spec.run_checks(spec, target, text)
        return {"checks": checks, "summary": verify_spec.summarize(checks, strict)}

    def test_zero_doc_example_passes_strict(self):
        for filename in ("sample_zero_doc_output.md", "sample_zero_doc_output.ko.md"):
            with self.subTest(filename=filename):
                result = self.verify(ROOT / "examples" / filename, FIXTURES / "zero_doc_py")
                self.assertTrue(result["summary"]["passed"], result["checks"])

    def test_autonomous_goal_passes_strict(self):
        result = self.verify(ROOT / "examples" / "sample_autonomous_goal.md", FIXTURES / "zero_doc_py")
        self.assertTrue(result["summary"]["passed"], result["checks"])

    def test_unity_examples_check_all_paths_and_reject_missing_controller(self):
        target = FIXTURES / "unity_project"
        for suffix in (".md", ".ko.md"):
            with self.subTest(suffix=suffix):
                spec = ROOT / "examples" / ("sample_unity_output" + suffix)
                result = self.verify(spec, target)
                self.assertTrue(result["summary"]["passed"], result["checks"])
                source = verify_spec.read_text(spec)
                broken = source.replace("PlayerController.cs:9", "NoController.cs:9")
                self.assertEqual(verify_spec.check_paths(broken, target, spec.parent)["status"], "fail")

    def test_wiki_example_passes_strict(self):
        result = self.verify(ROOT / "examples" / "sample_wiki_output.md", FIXTURES / "repo_docs_node")
        failing = [c for c in result["checks"] if c["status"] == "fail"]
        warnings = [c for c in result["checks"] if c["status"] == "warn"]
        self.assertFalse(failing, failing)
        self.assertFalse(warnings, warnings)
        self.assertTrue(result["summary"]["passed"])

    def test_examples_fail_against_the_wrong_target(self):
        # Cross-checking proves the verifier is actually reading the target, not the spec alone.
        result = self.verify(ROOT / "examples" / "sample_wiki_output.md", FIXTURES / "zero_doc_py")
        self.assertFalse(result["summary"]["passed"])


if __name__ == "__main__":
    unittest.main()
