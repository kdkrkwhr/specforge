# {{TASK_TITLE}}

> **specforge · SSoT-grounded mode** · target: `{{TARGET_PATH}}` · generated: {{DATE}}
> Source of truth: {{REPO_DOCS — cite `README.md` / `docs/` / `AGENTS.md`}}
> {{EXTERNAL_SSOT — cite the wiki / Notion / Confluence page URL and its revision or last-edited date}}
>
> A claim without a citation in the Source-of-Truth Ledger does not belong in this spec.
> Delete this block before handing the spec to a human.

## 1. Objective

{{One paragraph, phrased as an outcome. If the request conflicts with the docs, say so here and
resolve it in §3 (Doc Conflicts).}}

## 2. Source-of-Truth Ledger

Every requirement traces back to a document or an observed fact. Quote the smallest decisive
sentence, not the whole page.

| ID | Requirement | Source | Quote / evidence | Priority |
|---|---|---|---|---|
| R1 | {{...}} | {{`README.md#endpoints` / `https://wiki.../page/123@v14`}} | "{{quoted text}}" | must |
| R2 | {{...}} | {{`docs/architecture.md#order-state-machine`}} | "{{quoted text}}" | must |
| R3 | {{...}} | {{observed: `src/.../service.ts:41`}} | {{code fact}} | should |

Priority: `must` (acceptance-tested), `should` (expected, can be deferred with a note),
`may` (optional).

## 3. Doc Conflicts & Drift

| Conflict | Doc says | Code does | Decision | Decided by |
|---|---|---|---|---|
| {{...}} | {{...}} | {{...}} | {{follow doc / follow code / ask}} | {{name, date}} |

Rules of precedence when not stated: **code and tests > current docs > external wiki > comments**.
Any place the docs are stale must be listed here; do not silently implement the stale version.

## 4. Assumptions & Unknowns

| ID | Assumption | Basis | Impact if wrong |
|---|---|---|---|
| A1 | {{...}} | {{source}} | {{...}} |

## 5. Scope

### In scope

- {{...}}

### Out of scope

- {{...}}

## 6. Target Files

| Path | Action | Purpose | Requirement |
|---|---|---|---|
| `{{path}}` | MODIFY | {{...}} | R{{n}} |
| `{{path}}` | CREATE [NEW] | {{...}} | R{{n}} |
| `{{doc path}}` | MODIFY | update docs to match new behaviour | R{{n}} |

Action vocabulary: `MODIFY`, `CREATE [NEW]`, `DELETE (requires approval)`, `READ-ONLY`.
New paths must carry `[NEW]`.

## 7. Implementation Steps

### Step 1 — {{title}}

- **Files:** `{{path}}`
- **Change:** {{exact change}}
- **Satisfies:** R{{n}}
- **Verify:** {{command or assertion}}

### Step 2 — {{title}}

- **Files:** `{{path}}`
- **Change:** {{exact change}}
- **Satisfies:** R{{n}}
- **Verify:** {{command or assertion}}

## 8. Guardrails

- {{engine-specific rule from the scanner, e.g. "Unity: never edit .unity/.prefab/.mat/.asset/.meta YAML directly."}}
- Never hand-edit lockfiles ({{package-lock.json, yarn.lock, ...}}).
- Preserve documented public contracts: add fields, never rename or remove them without a
  versioned migration and an explicit R-item.
- When the implementation must diverge from a cited document, stop and record it in §3 instead
  of improvising.

## 9. Verification

### Commands

```bash
{{verification commands from the scanner}}
```

### Documentation check

- [ ] Every `must` requirement in §2 has a test or a reproduced manual check.
- [ ] Any doc that becomes stale is updated in the same change.
- [ ] No `TODO`, `TBD`, or "see wiki" left in the diff without a link.

## 10. Done Criteria

- [ ] {{Commands pass: exit code 0, N tests green.}}
- [ ] {{R1: concrete input → concrete output.}}
- [ ] {{R2: error/edge behaviour.}}
- [ ] {{Backward compatibility: existing test `{{name}}` still passes.}}
- [ ] {{No protected file modified.}}

## 11. Handoff Notes

- Citations that were unreachable (wiki auth, dead link) and how they were worked around.
- Anything a reviewer should diff twice.
