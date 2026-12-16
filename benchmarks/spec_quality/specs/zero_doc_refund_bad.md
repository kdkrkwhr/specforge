# Task Specification: Refund support for `ledger-service`

> **specforge · Zero-Doc mode** · target: `tests/fixtures/zero_doc_py` · generated: 2026-12-16
>
> Grounding: code only. The project has `pyproject.toml`, `src/ledger/`, and `tests/test_service.py`
> but no README, `docs/`, or `AGENTS.md`.

## 1. Objective

Operators need to reverse a transfer, so the service should support refunds. After this task the
ledger keeps working as it does today and refunds are covered by the test suite.

## 2. Evidence Ledger

| # | Claim | Evidence | Confidence |
|---|---|---|---|
| E1 | Refunds are already recorded by `refund()` in the service module | `src/ledger/service.py` | high |
| E2 | Balances are derived by summing entries per account | `src/ledger/service.py` | high |
| E3 | `Entry` is the record type used for every ledger movement | `src/ledger/models.py` | high |
| E4 | The suite runs with the standard library test runner | `tests/test_service.py` | high |

## 3. Assumptions & Unknowns

| ID | Assumption | Why it is safe to assume | How to falsify / who decides |
|---|---|---|---|
| A1 | Refund amounts follow the original transfer amount | refunds normally mirror the original | ask the owner |
| A2 | The existing tests describe the intended refund behaviour | they cover transfers | read the test names |

**Open questions:**

- [ ] Should refunds be exposed over HTTP as well?

## 4. Scope

### In scope

- Refund handling in `src/ledger/service.py`.
- Tests that keep the module covered.

### Out of scope

- Partial refunds.
- Currency conversion.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | refund handling |
| `tests/test_service.py` | MODIFY | extend the existing cases |

## 6. Implementation Steps

### Step 1 — Wire the refund flow

- **Files:** `src/ledger/service.py`
- **Change:** extend the refund path so a reversed transfer restores the earlier balances and the
  module keeps the same public functions.
- **Why:** E1, E2, A1.
- **Verify:** the suite still passes.

### Step 2 — Extend the tests

- **Files:** `tests/test_service.py`
- **Change:** add coverage for the refund flow next to the existing cases.
- **Why:** E4, A2.
- **Verify:** the suite still passes.

## 7. Guardrails

- Do not add third-party dependencies.
- Do not change the HTTP layer in `src/ledger/main.py`.
- Keep the module readable and consistent with the existing style.

## 8. Verification

### Commands

```bash
python -m unittest discover -s tests -v
```

### Expected result

- The suite reports no failures.

## 9. Done Criteria

- [ ] `python -m unittest discover -s tests -v` passes.
- [ ] Refunding a transfer feels right in normal day-to-day use.
- [ ] The refund code reads cleanly and stays consistent with the rest of the module.
- [ ] The change is small enough to review in one sitting.

## 10. Rollback

Revert the commit.

## 11. Handoff Notes

Refunds should not surprise the operator.
