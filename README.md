# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**English** · [한국어](README.ko.md)

**Turn a request like “add refunds” into a task spec your coding agent can check against the repository.**
Specforge scans code and docs, guides the agent through a Markdown template, then flags missing paths,
protected-file edits and gaps in the acceptance criteria before implementation.

[Install](#quick-start) · [Try the demo](#reproduce-the-demo) · [GPT-6.3 Astra Persistent Mode and Claude Code goals](#long-running-goals) · [CLI](#cli-reference)

![The verifier flags services.py on line 60. Correcting it to service.py changes FAIL 88/100 to PASS 100/100.](docs/verify-refund.gif)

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

**What changes when you ask for “add refunds”?** In the sample ledger, balances come from entries.
The agent needs to decide which entries to create and how to handle a repeated request.

| Question | Answer in the [verified refund spec](examples/sample_zero_doc_output.md) |
|---|---|
| Where does the change belong? | Modify `src/ledger/service.py` and create `[NEW] tests/test_refund.py`. |
| Which decision needs confirmation? | The spec assumes full refunds and preserves the original entries. |
| What counts as done? | Both balances return to their initial values. A second refund raises `ValueError`. Six tests must pass. |

## Long-running goals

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
For the [sample refund goal](examples/sample_autonomous_goal.md), the baseline is three tests and the
target is six. The 24-hour limit is a budget in the instructions. [Claude Code commands](https://code.claude.com/docs/en/commands)

```text
/goal Follow GOAL.md until all six ledger tests pass and the refund checks hold. Respect the file and time limits in the goal and report the final test output.
```

## Reproduce the demo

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

For a Unity double jump, scan the [Unity fixture](tests/fixtures/unity_project). The scan identifies
engine-managed assets and suggests a batch compile. The agent can scope the change to runtime C#
and keep prefab and scene files read-only.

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

Run these commands from the checkout. Both accept `--format markdown` (default), `--format json`,
`--version` and `--help`. Use `python3` if that is the Python 3.10+ executable on your system.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| Tool | Inputs and exit codes |
|---|---|
| [scan_context.py](skills/specforge/scripts/scan_context.py) | `--target` is required. `--max-depth` controls tree depth (0–12, default 3). Exit 0 on success including warnings, 1 for an invalid target. |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | `--spec` and `--target` are required. Exit 0 for pass, 1 for failed checks and 2 for usage errors. `--strict` fails on warnings too. |

<details>
<summary>What the verifier checks</summary>

| Check | Finding |
|---|---|
| `path-existence` | A referenced project path is missing and lacks a `[NEW]` marker. |
| `protected-files` | An instruction asks for a direct edit to an engine asset or lockfile. |
| `done-criteria` | Completion criteria are missing or too thin to check. |
| `verification-commands` | The spec lacks a recognized command such as `pytest`, `npm test` or `Unity -batchmode`. |
| `vagueness` | Terms like “TBD” or “as needed” leave a decision open. |
| `placeholders` | The template still contains unfilled fields. |
| `structure` | A section for the objective, scope, assumptions or target files is missing. |

</details>

## Development

Run `python -m unittest discover -s tests -v` from the repository root. [CI](.github/workflows/test.yml)
exercises Bash or PowerShell installation, checks the three examples in strict mode and tests
Python 3.10 and 3.12 on Ubuntu, Windows and macOS.

[MIT](LICENSE) © 2026 kdkrkwhr
