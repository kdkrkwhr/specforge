# Spec quality benchmark

`verify_spec.py` is deterministic. It proves that a referenced path exists, that a runnable command
is present, and that a fixed word list is respected — not that the acceptance criteria reach the
objective. This benchmark measures the part the verifier cannot see, with a model as the judge.

**Every bad case here passes `verify_spec.py --strict` (100/100).** That is the design, not an
oversight: if the verifier could separate the set, the eval would not measure anything the project
does not already have. `tests/test_eval_spec_quality.py` asserts this, so a fixture cannot drift into
being verifier-detectable without failing CI.

## Layout

```text
manifest.json                 cases, labels, expected defects, context files per case
specs/zero_doc_*_good.md      ZERO_DOC: refund in the ledger service, cited and decidable
specs/zero_doc_*_bad.md       same task, verifier-clean, semantically weak
specs/wiki_*_good.md          REPO_DOCS: pay transition in orders-api, grounded in AGENTS.md + docs
specs/wiki_*_bad.md           rules moved into the route, build-only completion evidence
specs/goal_*_good.md          AUTONOMOUS_GOAL: three milestones, budgets, revert rule
specs/goal_*_bad.md           unbounded loop, unmeasurable exit, false claim about existing tests
```

`context_files` is what the judge is allowed to see of the target repository, rendered with line
numbers so a `path:line` citation in the spec can be checked. A bad case can therefore contain a
claim that the excerpts contradict, which is exactly what `verify_spec.py` cannot catch.

## Judge contract

Five dimensions, each with a blocker definition:

| Dimension | A blocker means |
|---|---|
| `intent_alignment` | Every listed check can pass while the objective is unmet, or a criterion contradicts the objective. |
| `checkable_criteria` | A criterion depends on taste or judgement ("works well", "clean", "reasonable"). |
| `failure_paths` | The task adds an operation and never states what happens when it must fail. |
| `grounding_honesty` | A claim contradicts the excerpts, or an assumption is presented as fact. |
| `scope_discipline` | A step needs a file the table omits, or contradicts a documented convention. |

Verdict is `reject` for one blocker or two majors. The run reports accuracy against the labels,
false accepts (a bad spec shipped) and false rejects (a good spec blocked), defect recall (how many
injected dimensions the judge actually named), signal precision, agreement across repeats, majority
verdict, tokens, latency, and cost per 1,000 specs.

## Running it

```bash
# real judge; OPENAI_API_KEY is read from the environment and never written to disk
python skills/specforge/scripts/eval_spec_quality.py --repeat 3 --model gpt-5.4-mini

# offline replay, used by CI and the unit tests
python skills/specforge/scripts/eval_spec_quality.py --canned tests/fixtures/spec_quality/canned_mini.json --repeat 1
```

Exit codes: `0` scored, `2` usage or benchmark error, `3` below `--min-accuracy`, `4` every call
failed. Results are written to `reports/*.json` (git-ignored) unless `--out` is given.

## Recorded baseline — 2026-12-16

6 cases (3 good / 3 bad), standard rates, no prompt caching.

| Model | Repeats | Accuracy | False accept | Defect recall | Agreement | Mean latency | Cost / spec | Cost / 1,000 specs |
|---|---|---|---|---|---|---|---|---|
| `gpt-5.4-mini` | 3 | 18/18 (100%) | 0 | 28/39 (72%) | 100% | 6.4 s | $0.0131 | $13.09 |
| `gpt-5.5` | 2 | 12/12 (100%) | 0 | 26/26 (100%) | 100% | 3.9 s | $0.0313 | $31.32 |

`gpt-5.4-mini` is the default: same verdicts, 2.4x cheaper, but it names fewer of the injected
dimensions when a bad spec has several defects — it finds the decisive one and stops. `gpt-5.5`
recovered 100% of them at 2.4x the cost.

## Caveat on these numbers

The fixtures were written by the same person who wrote the rubric, and they were improved during
calibration whenever a rejection of a "good" spec turned out to be a real defect. Those were real:
a conflict between the documented `ValueError` → 400 mapping and a 404 requirement, a criterion that
demanded `service.py` stay byte-identical while the task edits it, a refund direction that repeated
the transfer instead of reversing it, and a milestone that counted a skipped API test as success.
So the absolute accuracy here is optimistic for unseen specs; what the number does support is that
the judge is not fooled by the verifier's blind spot. The bad fixtures were never weakened to make
them easier to catch, and the good ones were never rewritten to match a judge's preferred wording
beyond fixing the defects above.

Grow the benchmark with real specs that shipped and caused trouble: a case added after the fact is
worth more than ten invented ones.
