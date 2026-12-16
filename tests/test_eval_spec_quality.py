"""Tests for scripts/eval_spec_quality.py (standard library only, no network)."""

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
BENCH = ROOT / "benchmarks" / "spec_quality"
CANNED = Path(__file__).resolve().parent / "fixtures" / "spec_quality" / "canned_mini.json"
sys.path.insert(0, str(SCRIPTS))

import eval_spec_quality as ev  # noqa: E402
import verify_spec  # noqa: E402


def load_cases() -> list[ev.Case]:
    _, cases = ev.load_benchmark(BENCH)
    return cases


class BenchmarkTests(unittest.TestCase):
    def test_manifest_pairs_good_and_bad_per_branch(self):
        manifest, cases = ev.load_benchmark(BENCH)
        self.assertEqual(len(cases), 6)
        self.assertEqual([c.label for c in cases].count("good"), 3)
        self.assertEqual([c.label for c in cases].count("bad"), 3)
        branches = {c.branch for c in cases}
        self.assertEqual(branches, {"ZERO_DOC", "REPO_DOCS", "AUTONOMOUS_GOAL"})
        for branch in branches:
            labels = {c.label for c in cases if c.branch == branch}
            self.assertEqual(labels, {"good", "bad"}, branch)
        self.assertIn("specforge-spec-quality", manifest["name"])

    def test_bad_cases_are_verifier_clean_by_design(self):
        # The whole point: verify_spec.py --strict scores every case 100, so the
        # benchmark isolates the semantic layer the deterministic gate cannot see.
        for case in load_cases():
            with self.subTest(case=case.id):
                result = ev.verifier_result(case)
                self.assertTrue(result["available"], result)
                self.assertTrue(result["passed"], result)
                self.assertEqual(result["score"], 100, result)
                self.assertEqual(result["warning_count"], 0, result)

    def test_bad_cases_declare_injected_defects(self):
        for case in load_cases():
            with self.subTest(case=case.id):
                if case.label == "good":
                    self.assertEqual(case.expected_defects, ())
                else:
                    self.assertTrue(case.expected_defects)
                    self.assertTrue(set(case.expected_defects) <= set(ev.DIMENSIONS))

    def test_context_is_line_numbered_so_citations_can_be_checked(self):
        case = next(c for c in load_cases() if c.id == "zero-doc-good-refund")
        self.assertIn("1 | ", case.context)
        self.assertIn("service.py", case.context)

    def test_prompt_carries_rubric_spec_and_context(self):
        case = next(c for c in load_cases() if c.id == "wiki-bad-pay")
        messages = ev.build_messages(case)
        self.assertEqual([m["role"] for m in messages], ["system", "user"])
        system, user = messages[0]["content"], messages[1]["content"]
        for dimension in ev.DIMENSIONS:
            self.assertIn(dimension, system)
        self.assertNotIn("{{", system)
        self.assertIn("REPO_DOCS", user)
        self.assertIn(case.spec_text.strip()[:60], user)
        self.assertIn("<repository_excerpts", user)
        self.assertIn("docs/architecture.md", user)
        self.assertIn("Return the JSON judgement.", user)


class ParseTests(unittest.TestCase):
    def test_plain_fenced_and_prose_wrapped_json(self):
        payload = '{"verdict": "accept", "score": 91, "findings": [], "summary": "ok"}'
        for text in (
            payload,
            f"```json\n{payload}\n```",
            f"Here is my judgement:\n{payload}\nDone.",
            json.dumps({"judgement": json.loads(payload)}),
        ):
            with self.subTest(text=text[:32]):
                judgement = ev.parse_judgement(text)
                self.assertTrue(judgement.ok, judgement.error)
                self.assertEqual(judgement.verdict, "accept")
                self.assertEqual(judgement.score, 91)

    def test_unusable_responses_do_not_raise(self):
        for text in ("", "   ", "I cannot answer.", '{"verdict": "maybe"}', '{"score": 10}'):
            with self.subTest(text=text[:24]):
                judgement = ev.parse_judgement(text)
                self.assertFalse(judgement.ok)
                self.assertTrue(judgement.error)

    def test_unknown_dimension_and_severity_are_normalised(self):
        text = json.dumps(
            {
                "verdict": "REJECT",
                "score": 400,
                "findings": [
                    {"dimension": "style", "severity": "catastrophic", "quote": "x", "why": "y"},
                    {"dimension": "failure_paths", "severity": "blocker", "quote": "z", "why": "w"},
                ],
                "summary": "s",
            }
        )
        judgement = ev.parse_judgement(text)
        self.assertEqual(judgement.verdict, "reject")
        self.assertEqual(judgement.score, 100)
        self.assertEqual(judgement.findings[0]["dimension"], "other")
        self.assertEqual(judgement.findings[0]["severity"], "major")
        self.assertEqual(judgement.findings[1]["dimension"], "failure_paths")


class CostTests(unittest.TestCase):
    def test_price_lookup_accepts_snapshots_and_reports_unknown(self):
        self.assertEqual(ev.resolve_price("gpt-5.4-mini"), (0.75, 0.075, 4.50))
        self.assertEqual(ev.resolve_price("gpt-5.4-mini-2026-03-17"), (0.75, 0.075, 4.50))
        self.assertIsNone(ev.resolve_price("some-local-model"))
        self.assertEqual(ev.resolve_price("some-local-model", {"some-local-model": (1.0, 0.1, 2.0)}), (1.0, 0.1, 2.0))

    def test_cost_separates_cached_input_from_fresh_input(self):
        usage = {"prompt_tokens": 4000, "completion_tokens": 1000, "prompt_tokens_details": {"cached_tokens": 3000}}
        # 1000 fresh * 0.75 + 3000 cached * 0.075 + 1000 output * 4.5, per 1M tokens
        self.assertAlmostEqual(ev.cost_of(usage, ev.resolve_price("gpt-5.4-mini")), 0.005475, places=6)
        self.assertIsNone(ev.cost_of(usage, None))

    def test_price_override_parsing(self):
        self.assertEqual(ev.parse_price_overrides(["m=1,0.1,2"]), {"m": (1.0, 0.1, 2.0)})
        with self.assertRaises(ValueError):
            ev.parse_price_overrides(["m=1,2"])


def make_record(case: ev.Case, verdict: str, findings: list[dict] | None = None) -> ev.CallRecord:
    return ev.CallRecord(
        case_id=case.id,
        label=case.label,
        branch=case.branch,
        repeat=0,
        verdict=verdict,
        score=80,
        findings=findings or [],
        summary="",
        ok=True,
        error="",
        latency_s=1.0,
        usage={"prompt_tokens": 100, "completion_tokens": 50},
        cost_usd=0.001,
        model="stub",
    )


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()

    def test_perfect_judge_separates_the_set(self):
        records = [
            make_record(
                case,
                ev.EXPECTED_VERDICT[case.label],
                [{"dimension": d, "severity": "blocker", "quote": "", "why": ""} for d in case.expected_defects],
            )
            for case in self.cases
        ]
        summary = ev.score_records(records, self.cases)
        self.assertEqual(summary["accuracy"], 1.0)
        self.assertEqual(summary["false_accept"], 0)
        self.assertEqual(summary["false_reject"], 0)
        self.assertEqual(summary["defect_recall"], 1.0)
        self.assertEqual(summary["verdict_agreement"], 1.0)
        self.assertEqual(summary["majority_accuracy"], 1.0)

    def test_inverted_judge_scores_zero(self):
        records = [
            make_record(case, "reject" if ev.EXPECTED_VERDICT[case.label] == "accept" else "accept")
            for case in self.cases
        ]
        summary = ev.score_records(records, self.cases)
        self.assertEqual(summary["accuracy"], 0.0)
        self.assertEqual(summary["false_accept"], 3)
        self.assertEqual(summary["false_reject"], 3)
        self.assertEqual(summary["defect_recall"], 0.0)

    def test_parse_errors_count_as_wrong_and_repeats_measure_agreement(self):
        case = self.cases[0]
        broken = make_record(case, "")
        broken.ok = False
        broken.error = "empty response"
        records = [make_record(case, "accept"), broken]
        summary = ev.score_records(records, [case])
        self.assertEqual(summary["accuracy"], 0.5)
        self.assertEqual(summary["parse_errors"], 1)
        self.assertEqual(summary["verdict_agreement"], 0.0)

    def test_majority_verdict_tolerates_one_dissenting_repeat(self):
        case = self.cases[0]
        agreeing = [make_record(case, "accept") for _ in range(2)] + [make_record(case, "reject")]
        summary = ev.score_records(agreeing, [case])
        self.assertAlmostEqual(summary["accuracy"], 2 / 3, places=4)
        self.assertEqual(summary["majority_accuracy"], 1.0)
        self.assertEqual(summary["verdict_agreement"], 0.0)
        tied = [make_record(case, "accept"), make_record(case, "reject")]
        self.assertEqual(ev.score_records(tied, [case])["majority_accuracy"], 0.0)
        clear = [make_record(case, "accept") for _ in range(2)] + [make_record(case, "reject")] + [make_record(case, "accept")]
        self.assertEqual(ev.score_records(clear, [case])["majority_accuracy"], 1.0)

    def test_signal_precision_uses_only_expected_dimensions(self):
        bad = next(c for c in self.cases if c.id == "zero-doc-bad-refund")
        records = [
            make_record(
                bad,
                "reject",
                [
                    {"dimension": bad.expected_defects[0], "severity": "blocker", "quote": "", "why": ""},
                    {"dimension": "other", "severity": "minor", "quote": "", "why": ""},
                    {"dimension": "other", "severity": "major", "quote": "", "why": ""},
                ],
            )
        ]
        summary = ev.score_records(records, [bad])
        self.assertAlmostEqual(summary["signal_precision"], 0.5)
        self.assertAlmostEqual(summary["defect_recall"], 1 / len(bad.expected_defects))


class ManifestValidationTests(unittest.TestCase):
    def write_manifest(self, payload: dict, spec: str = "# Spec\n") -> Path:
        tmp = Path(self.tmp.name)
        (tmp / "specs").mkdir(exist_ok=True)
        (tmp / "specs" / "s.md").write_text(spec, encoding="utf-8")
        (tmp / "target").mkdir(exist_ok=True)
        path = tmp / "manifest.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp
        self.base_case = {
            "id": "c1",
            "label": "good",
            "branch": "ZERO_DOC",
            "spec": "specs/s.md",
            "target": "target",
            "context_files": [],
        }

    def tearDown(self):
        self._tmp.cleanup()

    def test_valid_minimal_manifest_loads(self):
        path = self.write_manifest({"cases": [self.base_case]})
        _, cases = ev.load_benchmark(path)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].id, "c1")

    def test_bad_data_is_rejected_with_a_message(self):
        broken_cases = [
            ({**self.base_case, "label": "maybe"}, "label must be"),
            ({**self.base_case, "id": ""}, "no id"),
            ({**self.base_case, "spec": "specs/missing.md"}, "spec file not found"),
            ({**self.base_case, "target": "../nope"}, "target directory not found"),
            ({**self.base_case, "label": "bad"}, "needs at least one expected defect"),
            ({**self.base_case, "label": "bad", "expected_defects": ["style"]}, "unknown defect"),
            ({**self.base_case, "branch": ""}, "branch is required"),
            ({**self.base_case, "context_files": ["missing.py"]}, "context file not found"),
        ]
        for payload, message in broken_cases:
            with self.subTest(message=message):
                path = self.write_manifest({"cases": [payload]})
                with self.assertRaises(ValueError) as caught:
                    ev.load_benchmark(path)
                self.assertIn(message, str(caught.exception))

    def test_duplicate_ids_and_empty_benchmarks_are_rejected(self):
        for payload, message in (
            ({"cases": [self.base_case, self.base_case]}, "duplicate case id"),
            ({"cases": []}, "no cases"),
        ):
            with self.subTest(message=message):
                path = self.write_manifest(payload)
                with self.assertRaises(ValueError) as caught:
                    ev.load_benchmark(path)
                self.assertIn(message, str(caught.exception))


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *args, key: str = ""):
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "OPENAI_API_KEY": key}
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "eval_spec_quality.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=False,
        )

    def test_canned_run_scores_without_an_api_key(self):
        out = self.tmp / "result.json"
        result = self.run_cli("--benchmark", str(BENCH), "--canned", str(CANNED), "--repeat", "1", "--out", str(out))
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["accuracy"], 1.0)
        self.assertEqual(payload["summary"]["calls"], 6)
        self.assertEqual(len(payload["cases"]), 6)
        self.assertTrue(all(row["verifier"]["passed"] for row in payload["cases"]))
        self.assertIn("specforge spec-quality eval", result.stdout)

    def test_canned_run_prints_markdown_table(self):
        out = self.tmp / "r.json"
        result = self.run_cli("--benchmark", str(BENCH), "--canned", str(CANNED), "--repeat", "1", "--out", str(out))
        self.assertIn("| Case | Expected | Judge | Verifier | Missed defects |", result.stdout)
        self.assertIn("verify_spec.py --strict", result.stdout)

    def test_accuracy_gate_exits_three(self):
        inverted = self.tmp / "inverted.json"
        canned = json.loads(CANNED.read_text(encoding="utf-8"))
        for case_id, entries in canned["responses"].items():
            entry = dict(entries[0])
            entry["verdict"] = "reject" if entry["verdict"] == "accept" else "accept"
            canned["responses"][case_id] = [entry]
        inverted.write_text(json.dumps(canned), encoding="utf-8")
        result = self.run_cli(
            "--benchmark", str(BENCH), "--canned", str(inverted), "--repeat", "1",
            "--out", str(self.tmp / "x.json"), "--min-accuracy", "0.9",
        )
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("below", result.stderr)

    def test_dry_run_needs_no_key(self):
        result = self.run_cli("--benchmark", str(BENCH), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("zero-doc-good-refund", result.stdout)
        self.assertIn("verify_spec=PASS", result.stdout)

    def test_missing_key_and_missing_benchmark_are_usage_errors(self):
        no_key = self.run_cli("--benchmark", str(BENCH), "--out", str(self.tmp / "x.json"))
        self.assertEqual(no_key.returncode, 2)
        self.assertIn("OPENAI_API_KEY", no_key.stderr)
        bad = self.run_cli("--benchmark", str(self.tmp / "nope"), "--dry-run")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("benchmark manifest not found", bad.stderr)

    def test_help_exits_zero(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("--canned", result.stdout)


if __name__ == "__main__":
    unittest.main()
