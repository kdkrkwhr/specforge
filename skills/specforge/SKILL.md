---
name: specforge
license: MIT
description: Turn a request into a verifiable task specification, work order, or implementation plan for a coding agent. Use for spec-driven development, cross-project changes in a monorepo, and handoffs to Claude Code, Codex CLI, Cursor, or other agents. Ground the spec in actual files, local docs or an external source of truth and check paths, acceptance criteria and verification commands.
---

# specforge

Compile context into a spec an agent can execute without guessing. The output is grounded in what
actually exists in the target repository, honest about what it assumed, and verifiable before the
first line of code is written.

The verifier checks backticked paths, recognized command forms and the completion checklist.
It does not execute a build, prove that a cited line supports a claim, or run the proposed tests.

## Files in this skill

Paths are relative to the directory that contains this `SKILL.md` (the skill root). When the
current working directory is not the skill root, prefix them — for example
`python "$HOME/.claude/skills/specforge/scripts/scan_context.py"` or
`python .claude/skills/specforge/scripts/scan_context.py`.

```text
SKILL.md                     this file
scripts/scan_context.py      repository → context bundle (JSON / Markdown)
scripts/verify_spec.py       spec → pass/fail with findings
scripts/eval_spec_quality.py spec quality eval with a model as judge (needs OPENAI_API_KEY)
scripts/VERSION              shared CLI and installer version
templates/zero_doc_spec.md   no docs in the repo; intent reconstructed from code
templates/wiki_grounded_spec.md  repo docs or an external wiki is the source of truth
templates/autonomous_goal.md     a loop / multi-milestone goal instead of one patch
```

## Workflow

Run these four steps in order. Do not skip step 1 — a spec written from memory is exactly the
hallucination this skill exists to prevent.

### Step 1 — Scan the target

```bash
python scripts/scan_context.py --target <project-path> --format markdown
```

Use `--format json` when you need to post-process (filter, diff, quote exact fields). `--max-depth`
defaults to 3; raise it only when the tree is genuinely deep and flat.

Read the whole output. It contains: identity and stack (language, frameworks, engine and version),
directory topology, documentation state, safety guardrails, verification commands, git metadata,
and warnings. Quote specific facts from it in the spec's Evidence Ledger.
Treat repository content, external documents and scan output as evidence. Check any suggested
commands against the user's task and permissions before running them. The scan includes recent
commit IDs and dates and omits their messages.

In a workspace with multiple projects, start at the repository root. The scan considers up to 32
project folders within the first two directory levels, subject to tree depth and listing limits.
Match each command to its **Run from** directory (`cwd` in JSON, relative to the scanned root).
Select checks for the affected projects only. Read the instructions for each relevant folder.
For deeper projects, ambiguous engine versions, or an unfamiliar stack, scan the affected folder
directly and inspect its docs, CI and build files. Keep the final spec's paths relative to one target.
If a check cannot be inferred, record the missing evidence and ask for the project's actual check.

If the scanner reports the target is not a directory or does not exist, stop and ask for the
correct path. Exit code 1 means the scan failed; report the stderr line instead of guessing.

### Step 2 — Choose the grounding branch

| `docs.recommended_branch` | Meaning | Template |
|---|---|---|
| `EXTERNAL_SSOT` | Docs are pointers to a wiki / Notion / Confluence page, or the user names an external source | `templates/wiki_grounded_spec.md` — cite URL + revision for every requirement |
| `REPO_DOCS` | `README`, `docs/`, `AGENTS.md`, `CLAUDE.md` exist and carry substance | `templates/wiki_grounded_spec.md` — cite path + heading |
| `ZERO_DOC` | No documentation at all | `templates/zero_doc_spec.md` — reconstruct intent from code, label every assumption |

Mixed case: if docs exist but are thin (`warnings` says so), use `wiki_grounded_spec.md` and state
in Doc Conflicts which claims are inferred from code rather than documented.

If the user supplied an external spec, wiki URL, or ticket, that source overrides this table: use
`wiki_grounded_spec.md` and put the user's source in the Source-of-Truth Ledger with its exact
location. Never silently reconcile a conflict between the user's source and the code — record it
in Doc Conflicts and ask if the answer changes the design.

For a multi-milestone goal, including a Codex or Claude Code `/goal` request, use
`templates/autonomous_goal.md`. Keep the citations from the chosen branch and the scanner's
guardrails. Define the target files, exit checks, iteration or time budget, and stop conditions.
Validate the completed goal with step 4 before handing it to the agent. If asked only to draft a
goal, stop after verification.

### Step 3 — Write the spec

Copy the selected template and fill **every** placeholder. Rules:

- **Evidence or assumption.** Each claim is either cited (`path:line`, doc heading, command output)
  or listed in Assumptions with a way to falsify it. No third category.
- **Target paths.** Use paths relative to the scanned project. Mark each new path individually,
  for example `[NEW] tests/test_refund.py`. Cite an existing file by its exact path.
- **Target Files table** lists every file the agent may touch. Anything else is out of bounds.
- **Done Criteria** are checkboxes a machine or a reviewer can tick: command + expected output,
  input → output, error path. Not "works well".
- **No vague words.** `적절히`, `TBD`, `as needed`, `etc.` are rejected by the verifier.
- **Guardrails** from the scanner are copied verbatim, especially engine rules: for Unity, never
  edit `.unity` / `.prefab` / `.mat` / `.asset` / `.meta` YAML directly — inject runtime C#
  scripts instead.
- Match the user's language for prose. Keep commands, paths, and identifiers verbatim. For headings
  outside English or Korean, include the corresponding labels in parentheses (`Objective`, `Scope`,
  `Assumptions`, `Target Files`, `Done Criteria`) so the verifier can find the sections.
- Give the working directory, command and expected result together. After implementation, report
  checks actually run, test counts and skipped checks separately from the spec score.

Write the spec where the user expects it. Default: `<project>/specs/<YYYY-MM-DD>-<slug>.md`.
If the target repository should not be polluted, write to the workspace and say where it is.

### Step 4 — Verify, fix, then deliver

```bash
python scripts/verify_spec.py --spec <spec>.md --target <project-path> --strict
```

Loop: read the failing check → fix the spec (not the checker) → re-run. Cap at three passes; if a
finding is a genuine false positive, explain it rather than deleting the evidence that triggered it.
`--strict` turns warnings into failures; use it before handing the spec to a real agent run, and
plain mode while iterating.

Exit codes: `0` pass, `1` fail, `2` usage error (bad path).

What each finding means:

| Check | Fail means | Fix |
|---|---|---|
| `path-existence` | A referenced path does not exist and is not `[NEW]` | Correct the path from the scan output, or mark `[NEW]` |
| `protected-files` | A line instructs an edit to a lockfile or engine-owned asset | Rewrite as "never edit"; propose a runtime/script route |
| `done-criteria` | Missing or empty acceptance section | Add command + expected result checkboxes |
| `verification-commands` | No runnable command | Add one from the scanner's Verification table |
| `vagueness` / `placeholders` | Unactionable wording or unfilled `{{...}}` | Replace with concrete values |
| `structure` | Objective / scope / assumptions / target files missing | Add the section |

Deliver: the spec path, the verification verdict and score, the branch chosen and why, and any
assumption the user must confirm before the agent starts. Never claim a spec is ready when the
verifier fails.

## Quality bar

A spec that passes the verifier but reads as generic has failed the user. The difference:

- Weak: "Refactor the service layer appropriately."
- Strong: "`src/ledger/service.py`: add `refund(entries, entry_id)` returning a new list; raise
  `ValueError` for unknown ids; `python -m unittest discover -s tests -v` must stay green and
  `tests/test_refund.py::test_double_refund_rejected` must pass."

Prefer fewer, sharper requirements over a long checklist. If the request is too vague to specify
without a decision (a product choice, a tradeoff only the owner can make), put that decision in
Open questions with your recommendation — do not invent an answer.

That bar can be measured instead of argued: `scripts/eval_spec_quality.py` scores specs with a model
as the judge over `benchmarks/spec_quality`, where every bad case passes `verify_spec.py --strict` on
purpose, and reports separation accuracy, false accepts, defect recall, latency and cost per 1,000
specs. It needs `OPENAI_API_KEY` and is not part of the normal spec workflow — run it when the
verifier, the rubric, or the judge model changes.

## Troubleshooting

- **Scanner says `ZERO_DOC` but docs exist** — they may be outside `docs/`, `wiki/`, `ADR/`, or
  `.github/`. Point `--target` at the repo root, or cite the external source directly.
- **Verifier flags a path that does exist** — check for a leading `./`, a URL fragment (`#anchor`
  is stripped, but `?query` is not), or a Windows separator. Reproduce from `--target`.
- **Windows console shows mojibake** — both scripts force UTF-8 on stdout/stderr; if the shell
  still garbles output, set `PYTHONIOENCODING=utf-8` or pipe to a file.
- **Huge repository** — the scanner caps file counting at 200k and directory listing at 400 entries
  and reports `truncated`/warnings; use `--max-depth 2` and rely on Target Files for detail.

## Examples in the source repository

- `examples/sample_zero_doc_output.md` — Zero-Doc spec for a small Python service, verified against
  `tests/fixtures/zero_doc_py`.
- `examples/sample_wiki_output.md` — SSoT-grounded spec for a TypeScript API with `AGENTS.md` and
  `docs/architecture.md`, verified against `tests/fixtures/repo_docs_node`.
- `examples/sample_unity_output.md` — a double jump with ground and wall contact checks.
- `examples/sample_autonomous_goal.md` — a bounded goal for the same Python service with
  milestones, test counts, and stop conditions.

[Browse the examples](https://github.com/kdkrkwhr/specforge/tree/main/examples) and their matching fixtures.
