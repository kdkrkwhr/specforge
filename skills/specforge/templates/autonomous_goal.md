# Goal: {{NORTH_STAR_GOAL}}

> **specforge · Autonomous goal mode** · target: `{{TARGET_PATH}}` · generated: {{DATE}}
> Use this template when the work is a loop, not a single patch: the agent plans, acts, verifies,
> and repeats until the stop conditions are met. The goal is fixed; the route is the agent's.
> Delete this block before handing the spec to a human.

## 1. Objective

{{One sentence that cannot be interpreted two ways. Example: "Every write endpoint rejects
cross-tenant access with 403 and the conformance suite proves it."}}

**Why now:** {{one or two lines of business or engineering context}}

### Assumptions and evidence

- {{State a claim, cite the file or command that supports it, and say what would disprove it.}}

## 2. Success Metrics

Machine-checkable, not adjectives. The loop runs until these hold.

| ID |Metric | Target | How it is measured |
|---|---|---|---|
| M1 | {{test suite}} | {{0 failures}} | `{{pytest -q}}` |
| M2 | {{coverage of touched modules}} | {{>= 80%}} | `{{coverage report}}` |
| M3 | {{latency / error rate / lint}} | {{...}} | {{command}} |
| M4 | {{no regression}} | {{existing suite unchanged}} | {{command}} |

### Done Criteria

- [ ] {{Run the exact command from the target root and state its expected result.}}
- [ ] {{Give an input, expected output, and failure case that prove the change works.}}

## 3. Scope and constraints

Hard boundaries. Violating one invalidates the run, even if the metrics improve.

- **Protected files:** {{.unity/.prefab/.mat/.asset/.meta, lockfiles, generated assets}} — read-only.
- **Public contracts:** {{API shapes, DB schema, CLI flags}} — additive changes only.
- **Dependencies:** no new runtime dependency unless approved in §4.
- **Style:** match surrounding code; no repo-wide reformatting.
- **Time / budget:** {{max iterations, max runtime, max tokens}}.

## 4. Autonomy Boundaries

| Action | Allowed without asking | Requires a checkpoint |
|---|---|---|
| Read any file in the repo | yes | — |
| Add or edit tests listed in §5 | yes | — |
| Edit source files listed in §5 | yes | — |
| Add a dependency | no | ask |
| Change public API / schema | no | ask |
| Delete files | no | ask |
| Run network calls / installs | {{yes/no}} | ask |
| Commit / push / open a PR | {{...}} | ask |

Checkpoint format: one short message — what you want to do, why, what happens if declined, and
the exact command or diff. Then **stop** until answered.

## 5. Target Files

| Path | Access | Notes |
|---|---|---|
| `{{src/...}}` | MODIFY | {{...}} |
| `[NEW] {{tests/...}}` | CREATE | {{...}} |
| `{{docs/...}}` | MODIFY | keep docs in sync |
| `{{...}}` | READ-ONLY | {{reason}} |
| `{{path to this goal file}}` | APPEND | §9 progress entries only |

Anything not listed is out of bounds; propose an update to this table instead of editing it.

## 6. Milestones

Ordered, each with an exit check. Do not start Mn+1 before Mn's exit check passes.

### M1 — {{foundation}}

- **Do:** {{...}}
- **Exit check:** {{command + expected output}}
- **Artifact:** {{files changed / test names}}

### M2 — {{core behaviour}}

- **Do:** {{...}}
- **Exit check:** {{command + expected output}}
- **Artifact:** {{...}}

### M3 — {{hardening / docs / cleanup}}

- **Do:** {{...}}
- **Exit check:** {{command + expected output}}
- **Artifact:** {{...}}

## 7. Loop Protocol

Repeat until every metric and checklist item in §2 holds or a stop condition in §8 triggers.

1. **Orient** — read the current state: `{{git status}}`, failing tests, last progress entry.
2. **Plan** — pick the smallest change that moves one metric. Write it in the progress log first.
3. **Act** — make the change. One concern per iteration.
4. **Verify** — run the relevant command from §2 or §6. Paste the result, not a summary.
5. **Record** — append one line to the progress log (below): iteration, change, command, result.
6. **Decide** — if green, move to the next milestone; if red, form a new hypothesis. Never repeat
   the identical failed action twice; change the approach or escalate.

## 8. Stop Conditions

Stop and report when **any** of these is true:

- All metrics and Done Criteria in §2 hold → **success**.
- The budget in §3 runs out → **stopped** (report completed checks and remaining work).
- {{N}} consecutive iterations without measurable progress → **stalled** (report hypotheses).
- A checkpoint action in §4 is required → **blocked** (ask, then wait).
- A protected file must change → **blocked** (propose an alternative design).
- Tests fail for reasons outside the working set → **blocked** (report the failing command and output).

## 9. Progress Log

Append-only. One line per iteration; the next run reads this first.

```text
# iter | change | command | result
001 | {{...}} | `{{...}}` | {{pass/fail + key numbers}}
002 | {{...}} | `{{...}}` | {{...}}
```

## 10. Final Report

When the loop ends, deliver exactly this:

1. **Outcome:** success / stopped / stalled / blocked, and the metric table with actual numbers.
2. **What changed:** files and why, in one line each.
3. **Evidence:** the final command outputs (not paraphrased).
4. **What did not change:** deferred items with the reason.
5. **Next step:** the single most valuable follow-up, and whether it needs a human decision.
