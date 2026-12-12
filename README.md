# specforge

**Compile your codebase into verified, executable task specs for AI coding agents.**

[![tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-brightgreen)](SKILL.md)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**English** | [한국어](README.ko.md)

---

## The problem

AI coding agents are confident and ungrounded. Give one a vague request and it will invent a file
that does not exist, hand-patch a Unity prefab, edit `package-lock.json`, and report "done" without
running anything. Prompting harder does not fix this, because the failure is missing context and
missing proof — not missing politeness.

## The solution

`specforge` is a two-command skill that changes what the agent is allowed to believe:

1. **`scan_context.py`** reads the real repository and emits a compact context bundle — stack,
   directory topology, documentation state, safety guardrails, verification commands, git metadata.
2. **A template** turns that bundle into a task spec with cited evidence, an explicit assumption
   list, a files-it-may-touch table, and measurable Done Criteria.
3. **`verify_spec.py`** gates the spec before an agent ever sees it: hallucinated paths, forbidden
   edits, vague wording, and missing verification all fail.

What it refuses to produce:

- a path that does not exist and is not marked `[NEW]`
- an instruction to edit engine-owned YAML or a lockfile
- a "done" without a runnable command and a checkable outcome
- a spec full of `적절히`, `TBD`, `as needed`, `etc.`

## Architecture

```text
target repository
      │
      ▼
scan_context.py ──► context bundle (json | markdown)
      │                    │
      │                    ├── ZERO_DOC ─────────► templates/zero_doc_spec.md
      │                    ├── REPO_DOCS ────────► templates/wiki_grounded_spec.md
      │                    └── EXTERNAL_SSOT ────► templates/wiki_grounded_spec.md
      │                                                  │
      │                                                  ▼
      │                                             spec.md
      │                                                  │
      └──────────────────────────────────────────► verify_spec.py
                                                         │
                                              FAIL ◄─────┤
                                                │        │
                                                └──► fix │
                                                         ▼
                                                   PASS ──► AI coding agent
```

```mermaid
flowchart LR
    A[Target repository] --> B[scan_context.py]
    B --> C[Context bundle]
    C -->|ZERO_DOC| D[zero_doc_spec.md]
    C -->|REPO_DOCS or EXTERNAL_SSOT| E[wiki_grounded_spec.md]
    C -->|multi-milestone loop| F[autonomous_goal.md]
    D --> G[spec.md]
    E --> G
    F --> G
    G --> H[verify_spec.py]
    H -->|FAIL| G
    H -->|PASS| I[AI coding agent]
```

## 30-second quick start

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge

./install.sh                 # Windows: .\install.ps1
cd ~/your-project

python ~/.claude/skills/specforge/scripts/scan_context.py --target . --format markdown
```

Then ask your agent:

> Use the specforge skill to write a task spec for adding refunds to this service.

Claude Code, Codex CLI, and Cursor all work: the skill is a standard `SKILL.md` plus a generated
`.cursor/rules/specforge.mdc` when you install into a repository.

## See it work

`scan_context.py` on a Unity project (trimmed):

```text
# specforge context — SkyRunner
> mode: ZERO_DOC · branch: ZERO_DOC
> engine: Unity 2022.3.16f1
> primary language: C# · files: 15

## 4. Safety Guardrails
- Unity project: never edit .unity, .prefab, .mat, .asset, or .meta YAML files directly.
  Serialized YAML carries fileIDs/guids that corrupt the project when hand-patched.
- Implement behaviour through runtime C# scripts injected or attached at runtime ...
- Protected patterns: *.unity, *.prefab, *.mat, *.asset, *.meta

## 5. Verification Commands
| compile | Unity -batchmode -nographics -quit -projectPath . -logFile - | ... |
```

`verify_spec.py` on a real spec (trimmed):

```text
# specforge verification — PASS
- errors: 0 · warnings: 0 · score: 100/100 · strict: True

| Check | Status | Summary |
| path-existence | pass | 31 referenced path(s) checked; all resolve (4 marked [NEW]) |
| protected-files | pass | No unsafe protected-file instruction |
| done-criteria | pass | Done Criteria present (6 checklist item(s)) |
| verification-commands | pass | 1 executable verification command(s) found |
```

## Three prompts that used to go wrong

### 1. Zero-Doc Python service — "add refunds"

The repository has no README, no docs, no `AGENTS.md`. The spec cannot cite anything, so it
reconstructs behaviour from code and labels every guess:

> "Balance is derived by summing entries, never stored (`src/ledger/service.py`). ASSUMPTION A2:
> refunds append entries rather than deleting originals."

→ Verified result: [`examples/sample_zero_doc_output.md`](examples/sample_zero_doc_output.md)
(100/100, strict)

### 2. Documented TypeScript API — "record a cancellation reason"

`AGENTS.md` says *"Public API responses must stay backward compatible; add fields, never rename
them"* and `docs/architecture.md` defines the cancellation window. Both become cited requirements
with a conflict table for what the docs do not cover.

→ Verified result: [`examples/sample_wiki_output.md`](examples/sample_wiki_output.md)
(100/100, strict)

### 3. Unity gameplay change — "add a double jump"

Without specforge, an agent edits `Player.prefab` YAML and breaks the scene. With it, the scanner
detects Unity 2022.3.16f1 and the spec is forced onto the safe route: add behaviour in a runtime C#
script, never touch `.prefab` / `.unity` / `.mat` / `.asset` / `.meta`, and verify with a batchmode
compile whose log has no `error CS` lines.

→ Shape: [`templates/zero_doc_spec.md`](templates/zero_doc_spec.md)

For long-running work, use [`templates/autonomous_goal.md`](templates/autonomous_goal.md): success
metrics, milestones with exit checks, a loop protocol, and stop conditions a stalled agent must obey.

## Install

| Command | What it does |
|---|---|
| `./install.sh` | Global install into `~/.claude/skills/specforge` and `~/.codex/skills/specforge` |
| `./install.sh --project <path>` | Repository install into `<path>/.claude/skills`, `<path>/.codex/skills`, plus `<path>/.cursor/rules/specforge.mdc` |
| `./install.sh --uninstall` | Remove the global install |
| `./install.sh --project <path> --uninstall` | Remove the repository install and the Cursor rule |
| `./install.sh --dry-run` | Print the plan without writing |
| `.\install.ps1 [-Project <path>] [-Uninstall] [-DryRun]` | Same on Windows PowerShell |

Both installers copy `SKILL.md`, `scripts/`, and `templates/`, exclude `__pycache__`, and smoke-test
the scanner from the installed path. The Cursor rule is written with UTF-8 **without BOM** and
`alwaysApply: false`, so it only activates when referenced.

## CLI reference

### `scripts/scan_context.py`

| Flag | Default | Description |
|---|---|---|
| `--target <path>` | required | Project directory to scan |
| `--format json\|markdown` | `markdown` | Machine-readable bundle or agent-readable brief |
| `--max-depth <n>` | `3` | Directory listing depth (0–12) |
| `--version` | — | Print version |

Output sections: project identity & stack · directory topology · source of truth / docs · safety
guardrails · verification commands · git metadata · warnings.

Exit codes: `0` scan completed (degraded results are warnings), `1` invalid target or fatal error.

### `scripts/verify_spec.py`

| Flag | Default | Description |
|---|---|---|
| `--spec <file>` | required | Markdown spec to verify |
| `--target <path>` | required | Project the spec targets |
| `--strict` | off | Treat warnings as failures |
| `--format json\|markdown` | `markdown` | Report format |
| `--version` | — | Print version |

| Check | Fails when |
|---|---|
| `path-existence` | a referenced path does not exist and is not `[NEW]` |
| `protected-files` | a line instructs editing `.unity` / `.prefab` / `.mat` / `.asset` / `.meta` / lockfiles |
| `done-criteria` | no Done Criteria section, or it is empty |
| `verification-commands` | no runnable command (`pytest`, `npm test`, `cargo test`, `go test`, `Unity -batchmode`, ...) |
| `vagueness` | `적절히`, `TBD`, `as needed`, `etc.` and similar (warning; fail under `--strict`) |
| `placeholders` | unfilled `{{...}}`, `<PLACEHOLDER>`, `INSERT`, `YOUR_...` (warning) |
| `structure` | Objective / Scope / Assumptions / Target files missing (warning) |

Exit codes: `0` pass, `1` fail, `2` usage error (bad spec or target path).

## How grounding works

The scanner classifies documentation and the spec follows the strictest honest branch:

| Mode | Detected when | Template | Rule |
|---|---|---|---|
| `EXTERNAL_SSOT` | docs are link-only, or the user names a wiki / Notion / Confluence page | `wiki_grounded_spec.md` | every requirement cites URL + revision |
| `REPO_DOCS` | `README`, `docs/`, `ADR/`, `AGENTS.md`, `CLAUDE.md` carry substance | `wiki_grounded_spec.md` | every requirement cites path + heading |
| `ZERO_DOC` | no documentation at all | `zero_doc_spec.md` | every claim is evidence or a falsifiable assumption |

Precedence when sources disagree: **code and tests > current docs > external wiki > comments**.
Conflicts are recorded in a table, never silently resolved.

## What counts as done

A spec ships only when it has:

- a Target Files table where every path exists or is `[NEW]`
- at least one executable verification command
- Done Criteria that a machine or a reviewer can tick: command + expected output, input → output,
  error path
- guardrails copied from the scanner, including engine-specific ones
- `verify_spec.py --strict` returning `PASS`

## Repository layout

```text
specforge/
├── SKILL.md                     agent skill definition (Claude Code / Codex / Cursor)
├── scripts/
│   ├── scan_context.py          repository → context bundle
│   └── verify_spec.py           spec → pass/fail
├── templates/
│   ├── zero_doc_spec.md
│   ├── wiki_grounded_spec.md
│   └── autonomous_goal.md
├── examples/
│   ├── sample_zero_doc_output.md
│   └── sample_wiki_output.md
├── tests/
│   ├── test_scan_context.py
│   ├── test_verify_spec.py
│   ├── test_install_and_examples.py
│   └── fixtures/                zero-doc Python, Node/TS with docs, Unity project
├── install.sh / install.ps1
└── .github/workflows/test.yml   Ubuntu · Windows · macOS × Python 3.10 · 3.12
```

## Design principles

- **Zero dependencies.** Python standard library only; runs where the agent runs, including locked-down CI.
- **Windows-safe.** Every read uses `utf-8` with `errors="replace"`; stdout/stderr are reconfigured to
  UTF-8, so `cp1252` and `cp949` consoles never crash the scan.
- **Degrade, never die.** Corrupt `package.json`, invalid TOML, unreadable directories, non-git
  folders, and broken encodings become warnings, not tracebacks.
- **The verifier is the product.** A beautiful template that cannot fail is a suggestion. The gate is
  what makes the spec executable.

## Development

```bash
python -m unittest discover -s tests -v
python scripts/scan_context.py --target tests/fixtures/unity_project --format markdown
python scripts/verify_spec.py --spec examples/sample_wiki_output.md --target tests/fixtures/repo_docs_node --strict
```

The suite also exercises `install.sh` (skipped on Windows) and asserts both examples stay
verifier-clean, so documentation cannot drift from behaviour.

## License

[MIT](LICENSE) © 2026 kdkrkwhr
