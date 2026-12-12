# {{TASK_TITLE}}

> **specforge · Zero-Doc mode** · target: `{{TARGET_PATH}}` · generated: {{DATE}}
>
> Grounding: **code only**. No `README`, `docs/`, `AGENTS.md`, or `CLAUDE.md` was found.
> Every statement below is either observed in the repository (with `file:line` evidence) or
> explicitly labelled as an assumption. Delete this block before handing the spec to a human.

## 1. Objective

{{One paragraph: what must be true after this task that is not true now. State the user-visible
outcome, not the implementation. If the request came from a person, quote the request verbatim.}}

**Non-goals** (explicitly not part of this task):

- {{...}}

## 2. Evidence Ledger

What the scanner and code reading actually established. Keep the evidence column concrete —
`path:line` or a command output — so a reviewer can re-check it.

| # | Claim | Evidence | Confidence |
|---|---|---|---|
| E1 | {{e.g. "transfers are applied by appending two entries"}} | `{{src/.../service.py:31-38}}` | high |
| E2 | {{...}} | `{{...}}` | medium |
| E3 | {{...}} | `{{...}}` | low |

## 3. Assumptions & Unknowns

Zero-Doc tasks are decided by assumptions. Make them falsifiable instead of hiding them in prose.

| ID | Assumption | Why it is safe to assume | How to falsify / who decides |
|---|---|---|---|
| A1 | {{e.g. "amounts are integer cents"}} | {{all models use `*_cents`}} | {{grep for float amounts; ask owner}} |
| A2 | {{...}} | {{...}} | {{...}} |

**Open questions** (must be answered before implementation if the answer changes the design):

- [ ] {{question}} — owner: {{...}}

## 4. Scope

### In scope

- {{Behaviour, module, or endpoint that changes.}}
- {{Tests that must be added or updated.}}

### Out of scope

- {{Refactors, renames, dependency bumps, formatting sweeps.}}
- {{Anything requiring a schema migration unless listed below.}}

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `{{src/.../service.py}}` | MODIFY | {{...}} |
| `{{src/.../models.py}}` | MODIFY | {{...}} |
| `{{tests/...}}` | CREATE [NEW] | {{...}} |

Action vocabulary: `MODIFY`, `CREATE [NEW]`, `DELETE (requires approval)`, `READ-ONLY`.
Any path that does not exist yet **must** carry `[NEW]`; the verifier treats unmarked missing
paths as hallucinations.

## 6. Implementation Steps

Each step must be independently verifiable. No step may require editing a protected file
(see Guardrails).

### Step 1 — {{short imperative title}}

- **Files:** `{{path}}`
- **Change:** {{what exactly changes: function signature, branch, error type, response shape}}
- **Why:** {{which objective or evidence item this serves}}
- **Verify:** {{command or assertion that proves this step}}

### Step 2 — {{...}}

- **Files:** `{{path}}`
- **Change:** {{...}}
- **Why:** {{...}}
- **Verify:** {{...}}

## 7. Guardrails

Copied from `scan_context.py`. These are hard rules, not preferences.

- {{engine-specific rule, e.g. "Unity: never edit .unity/.prefab/.mat/.asset/.meta YAML directly; inject runtime C# scripts instead."}}
- Never hand-edit dependency lockfiles ({{package-lock.json, poetry.lock, ...}}); regenerate them with the package manager.
- Do not modify files outside the Target Files table.
- Do not add third-party dependencies unless listed under Open questions and approved.
- Do not reformat, rename, or reorder unrelated code.
- Keep existing public behaviour unless the Objective says otherwise.

## 8. Verification

### Commands

```bash
{{verification commands from the scanner, one per line}}
```

### Expected result

- {{exit code 0 and N tests passing}}
- {{new test names that must exist and pass}}
- {{manual check if the behaviour is not unit-testable}}

## 9. Done Criteria

- [ ] {{All commands above run and pass.}}
- [ ] {{Specific observable behaviour: input → output.}}
- [ ] {{Error path: invalid input → expected exception/status.}}
- [ ] {{No protected file modified: `git status --porcelain` shows only Target Files.}}
- [ ] {{No new dependency added.}}

## 10. Rollback

- Revert commit `{{sha}}` or restore the touched files from `{{base branch}}`.
- No data migration / no irreversible operation: {{confirm}}.

## 11. Handoff Notes

- Anything the next agent must know but cannot see from the diff.
- Known flaky commands, environment quirks, or platform differences (Windows `cp949` consoles,
  macOS case-insensitive filesystem, etc.).
