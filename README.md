# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Install via Skills.sh](https://img.shields.io/badge/Skills.sh-Install-24292f)](https://www.skills.sh/kdkrkwhr/specforge/specforge)

**English** · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

**Turn a request like “add refunds” into a task spec your coding agent can check against the repository.**
Specforge scans code and docs, guides the agent through a Markdown template, then flags missing paths,
protected-file edits and gaps in the acceptance criteria before implementation.

[Install](#quick-start) · [Draft a spec](#from-one-request-to-a-task-spec) · [Verify it](#reproduce-the-demo) · [GPT-6.3 Astra Persistent Mode and Claude Code goals](#long-running-goals) · [CLI](#cli-reference)

![A Unity project scan identifies repository docs and protected assets before the agent verifies a task spec.](docs/specforge-demo-en.gif)

*Illustrative Unity session. See the [latest release](https://github.com/kdkrkwhr/specforge/releases/latest) for the current version.*

## Quick start

Choose one method. The scanner and verifier use only the Python 3.10+ standard library.

**Claude Code** · In a session on v2.1.275 or later, install the plugin and its marketplace together. [Installation guide](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)

```text
/plugin install specforge --marketplace kdkrkwhr/specforge
```

**Codex CLI** · In a Codex session, give the installer the URL of the skill directory.

```text
$skill-installer install https://github.com/kdkrkwhr/specforge/tree/main/skills/specforge
```

**Skills CLI** · In a terminal at your project root, choose your agents when prompted. Requires Node.js and npx.

```bash
npx skills add kdkrkwhr/specforge
```

For Cursor rules or a Python-only setup, use the [bundled installers](#bundled-installers).
Start a new session in the target repository if the skill list is cached.

### Ask for a spec

| Agent | Paste into the agent chat |
|---|---|
| Claude Code plugin | `/specforge:specforge Draft a refund spec. Check it in strict mode before handing it back.` |
| Codex CLI | `$specforge Write a refund spec. Cite the balance calculation and test a second refund.` |
| Cursor project rule | `@specforge Draft a refund spec. List allowed files and the command that proves the change.` |

### From one request to a task spec

The ledger sums entries to calculate each balance. The agent reads that code and proposes
offsetting entries so the original transfer stays in the ledger. It flags full refunds as an
assumption for the owner to confirm. [Read the refund spec](examples/sample_zero_doc_output.md)

![The agent turns a refund request into refund.md with evidence, assumptions, target files and a repeat-refund test.](docs/draft-en.gif)

### Trace requirements to repository docs

An order cancellation reason affects two existing contracts. The agent cites the API compatibility
rule in `AGENTS.md` and the shipping cutoff in the architecture guide, then specifies tests for
omitted reasons and shipped orders. [Read the cancellation spec](examples/sample_wiki_output.md)

![The agent cites AGENTS.md and the cancellation window to specify an optional field and an HTTP 409 test.](docs/sources-en.gif)

## Long-running goals

The [refund goal](examples/sample_autonomous_goal.md) starts with three existing tests.
Each milestone adds one case. The goal defines what to check and when the agent should stop.

![The agent drafts GOAL.md with test targets of four, five and six passing tests and explicit stop conditions.](docs/goal-en.gif)

### GPT-6.3 Astra Persistent Mode (`/goal`)

Use the [autonomous goal template](skills/specforge/templates/autonomous_goal.md) to give a coding
agent milestones, exit checks, allowed files and a stopping point. On supported Codex clients,
`/goal` and `/persistent` enable Persistent mode with GPT-6.3 Astra. [OpenAI guide](https://learn.chatgpt.com/docs/long-running-work?surface=app)

Ask `$specforge` to draft and strictly verify `GOAL.md` first. Review it, then run this in the target project.

```text
/goal Follow GOAL.md. Run each milestone check, record the results and stop on success, a blocker, two attempts without progress or 24 hours, whichever comes first.
```

### Claude Code autonomous work

Ask `/specforge:specforge` to prepare the goal. In Claude Code, `/goal` accepts a completion condition.
The 24-hour limit is a budget in the instructions. [Claude Code commands](https://code.claude.com/docs/en/commands)

```text
/goal Follow GOAL.md until all six ledger tests pass and the refund checks hold. Respect the file and time limits in the goal and report the final test output.
```

## Reproduce the demo

![The verifier flags services.py on line 60. Correcting it to service.py changes FAIL 88/100 to PASS 100/100.](docs/verify-refund.gif)

Run these commands from a fresh checkout. The included fixtures make the demo independent of your own project.

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge
python skills/specforge/scripts/scan_context.py --target tests/fixtures/zero_doc_py
python -c "import shutil; shutil.copyfile('examples/sample_zero_doc_output.md', 'refund.md')"
python skills/specforge/scripts/verify_spec.py --spec refund.md --target tests/fixtures/zero_doc_py --strict
```

1. In the **Target Files** table of `refund.md`, change just `src/ledger/service.py` to `src/ledger/services.py`.
2. Repeat the last command. It reports `FAIL`, `88/100` and the missing path on line 60.
3. Remove the extra `s` and repeat. All 31 path references resolve or carry `[NEW]`. The score returns to `100/100`.

A passing result covers the written spec. The implementing agent still needs to run the tests and report the results.

## Choosing a template

The [skill](skills/specforge/SKILL.md) starts with a scan of the target's stack, project structure,
documentation, guardrails and verification commands. It records conflicts between code and docs
so reviewers can resolve them before work begins.

| Evidence available | How the agent drafts the spec |
|---|---|
| `ZERO_DOC` | Use [code and tests](skills/specforge/templates/zero_doc_spec.md) to explain behavior. Label assumptions and how to check them. [Python example](examples/sample_zero_doc_output.md) |
| `REPO_DOCS` | Cite file paths and headings in the [grounded template](skills/specforge/templates/wiki_grounded_spec.md). [TypeScript cancellation example](examples/sample_wiki_output.md) |
| `EXTERNAL_SSOT` | Cite the wiki URL and revision for each requirement. Flag conflicts with current code. |
| Multiple milestones | Use the [goal template](skills/specforge/templates/autonomous_goal.md) with the same evidence, a budget and a check for each milestone. |

## Working across projects

Ask the agent to scan the repository root and name the working directory for each check.
Try it on the bundled projects from the Specforge checkout.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures
```

| Run from | Example check | What it checks |
|---|---|---|
| `zero_doc_py` | `python -m unittest discover -s tests -v` | Ledger behavior |
| `repo_docs_node` | `npm test` | Order tests, with the project's dev dependencies installed |

**Run from** is relative to the scan target. JSON exposes it as `verification.commands[].cwd`.
Keep paths in the spec relative to that same target, including source references like
`zero_doc_py/src/ledger/service.py:1`. The scanner suggests commands. Review them before execution.

Discovery covers up to 32 project folders within the first two directory levels, subject to
`--max-depth` and the directory listing limit. It recognizes Python, Node, Go, Rust, Java,
.NET and Unity project markers. For deeper layouts or other stacks, target the relevant folder
directly and use its build instructions and CI as evidence.

### Unity double jump

The [spec](examples/sample_unity_output.md) limits the player to two jumps until landing.
The [implementation and Play Mode check](examples/unity) exercise a wall contact and a second
jump sequence after landing. From the checkout root, validate the spec with Python alone.

```bash
python skills/specforge/scripts/verify_spec.py --spec examples/sample_unity_output.md --target tests/fixtures/unity_project --strict
```

For the optional physics check, set `UNITY_EDITOR` to the full path of a licensed Unity Editor
and run `python examples/unity/run_checks.py`. The runner creates a temporary project and
expects `JumpChecks PASS 7/7`. Add `--before` to reproduce the third-jump failure.
The scan fixture records 2022.3.16f1. The separate Play Mode check was run on 6000.3.30f1.

## Bundled installers

From the cloned Specforge repository, choose the scope you need. Replace the example path with an existing directory.

| Scope | macOS / Linux | Windows PowerShell |
|---|---|---|
| Current user | `./install.sh` | `.\install.ps1` |
| Project and Cursor rule | `./install.sh --project ../my-app` | `.\install.ps1 -Project ..\my-app` |
| Preview changes | Add `--dry-run` | Add `-DryRun` |
| Remove from the same scope | Add `--uninstall` | Add `-Uninstall` |
| Show version | `./install.sh --version` | `.\install.ps1 -Version` |

The installers copy [the skill directory](skills/specforge) into `.claude/skills/specforge`,
`.agents/skills/specforge` and the legacy `.codex/skills/specforge` under the selected root.
Project installs also write `.cursor/rules/specforge.mdc` with `alwaysApply: false`.
With a direct Claude Code skill install, invoke `/specforge`.

## CLI reference

The scan includes recent commit IDs and dates. The JSON `subject` field is an empty string.

Run these commands from the checkout. All three accept `--format markdown` (default), `--format json`,
`--version` and `--help` where the flag applies. Use `python3` if that is the Python 3.10+ executable
on your system.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| Tool | Inputs and exit codes |
|---|---|
| [scan_context.py](skills/specforge/scripts/scan_context.py) | `--target` is required. `--max-depth` controls tree depth (0–12, default 3). Exit 0 on success including warnings, 1 for an invalid target. |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | `--spec` and `--target` are required. Exit 0 for pass, 1 for failed checks and 2 for usage errors. `--strict` fails on warnings too. |
| [eval_spec_quality.py](skills/specforge/scripts/eval_spec_quality.py) | `--benchmark` defaults to [benchmarks/spec_quality](benchmarks/spec_quality). Needs `OPENAI_API_KEY`, or `--canned` to replay recorded judgements offline. Exit 0 for a scored run, 2 for usage or benchmark errors, 3 below `--min-accuracy` and 4 when every call failed. |

<details>
<summary>What the verifier checks</summary>

| Check | Finding |
|---|---|
| `path-existence` | A referenced path is missing from the target project and lacks a `[NEW]` marker. |
| `protected-files` | An instruction asks for a direct edit to an engine asset or lockfile. |
| `done-criteria` | Completion criteria are missing or too thin to check. |
| `verification-commands` | The spec lacks a recognized command such as `pytest`, `npm test` or `Unity -batchmode`. |
| `vagueness` | Terms like “TBD” or “as needed” leave a decision open. |
| `placeholders` | The template still contains unfilled fields. |
| `structure` | A section for the objective, scope, assumptions or target files is missing. |

</details>

## Spec quality eval

The verifier is deterministic: it can prove that a path exists and that a command is runnable, not
that the criteria reach the objective. A spec can score 100/100 there and still accept work that
never happens. `eval_spec_quality.py` measures that layer with a model as the judge over
[benchmarks/spec_quality](benchmarks/spec_quality) — three grounding branches, each with one good and
one bad spec, where **every bad case passes `verify_spec.py --strict` on purpose**.

```bash
export OPENAI_API_KEY=...   # read from the environment; never written to disk
python skills/specforge/scripts/eval_spec_quality.py --repeat 3 --model gpt-5.4-mini

# offline: replay recorded judgements, no key and no network
python skills/specforge/scripts/eval_spec_quality.py --canned tests/fixtures/spec_quality/canned_mini.json --repeat 1 --out /tmp/eval.json
```

The judge answers with a verdict, a score and findings on five dimensions: intent alignment,
checkable criteria, failure paths, grounding honesty and scope discipline. The run reports accuracy
against the labels, the false-accept and false-reject rate, defect recall, agreement across repeats,
prompt and completion tokens, latency, and cost per 1,000 specs from a per-model price table (override
it with `--price model=in,cached,out`). Results land as JSON in `reports/`, which git ignores.

## Development

Run `python -m unittest discover -s tests -v` from the repository root. [CI](.github/workflows/test.yml)
exercises Bash or PowerShell installation, checks the shipped examples in strict mode and tests
Python 3.10 and 3.12 on Ubuntu, Windows and macOS.

[MIT](LICENSE) © 2026 kdkrkwhr
