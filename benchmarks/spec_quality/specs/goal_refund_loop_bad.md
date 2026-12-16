# Goal: Make the ledger refund flow production-ready

> **specforge · Autonomous goal** · target: `tests/fixtures/zero_doc_py` · generated: 2026-12-16
>
> Grounding: code only. The loop works through the ledger module until the refund flow is in good
> shape.

## 1. Objective

Operators need refunds, and the module needs to end up in a better place than it is now. Work through
the ledger module, add the refund flow, and keep improving it until the implementation is robust and
the code quality is noticeably better.

### Assumptions and evidence

| ID | Assumption / claim | Evidence | How to falsify |
|---|---|---|---|
| E1 | Property-based tests for the ledger already exist under `tests/` | `tests/test_service.py` | list the test files |
| E2 | A transfer appends two entries | `src/ledger/service.py` | read `transfer()` |
| A1 | Refunds are full-amount only | refunds normally mirror the original | ask the owner |
| A2 | The HTTP layer can stay as it is for now | the module already imports FastAPI | read `src/ledger/main.py` |

## 2. Success Metrics

| Metric | Target |
|---|---|
| Refund flow | works end to end |
| Code quality | noticeably better than before |
| Robustness | the module handles real usage |

### Done Criteria

- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] The refund flow is implemented properly.
- [ ] The module is robust and handles real usage.
- [ ] The code is cleaner than when the loop started.

## 3. Scope and constraints

- In scope: `src/ledger/service.py`, `tests/test_service.py`, and anything else the refund flow needs.
- Out of scope: unrelated refactors.
- No new dependency.

## 4. Autonomy Boundaries

- The loop may edit anything in `src/ledger/` and `tests/`.
- The loop decides when the result is good enough.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | refund flow |
| `src/ledger/main.py` | MODIFY | expose the refund |
| `tests/test_service.py` | MODIFY | cover the refund |
| `[NEW] tests/test_refund_properties.py` | CREATE | property tests for the refund flow |

## 6. Milestones

### M1 — Add the refund flow

- **Objective:** refunds work.
- **Files:** `src/ledger/service.py`, `tests/test_service.py`
- **Done when:** refunding a transfer gives back the money.
- **Verify:** `python -m unittest discover -s tests -v`.

### M2 — Add property tests

- **Objective:** cover the refund flow with the property tests the repository already uses.
- **Files:** `[NEW] tests/test_refund_properties.py`
- **Done when:** the property tests pass and cover the refund flow well.
- **Verify:** `python -m unittest discover -s tests -v`.

### M3 — Expose it over HTTP

- **Objective:** operators can call the refund from the API.
- **Files:** `src/ledger/main.py`
- **Done when:** the endpoint works for the operator.
- **Verify:** `python -m unittest discover -s tests -v`.

## 7. Loop Protocol

Work through the milestones, run the suite after each change, and keep going until the module feels
production-ready. If something breaks, fix it and run again.

## 8. Stop Conditions

The loop stops when the refund flow is robust and the code quality is noticeably better.

## 9. Progress Log

| iter | milestone | change | command | result |
|---|---|---|---|---|
| 1 | M1 | | `python -m unittest discover -s tests -v` | |

## 10. Final Report

Summarise what improved and why the module is production-ready now.
