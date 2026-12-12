# Task Specification: Add transfer refunds to `ledger-service`

> **specforge · Zero-Doc mode** · target: `tests/fixtures/zero_doc_py` · generated: 2026-12-12
>
> Grounding: code only. The project has `pyproject.toml`, `src/ledger/`, and `tests/test_service.py`
> but no README, docs directory, `AGENTS.md`, or `CLAUDE.md`. Every claim below is either observed
> in the code or listed as an assumption.

## 1. Objective

Let an operator reverse a bookkeeping transfer. After this task, `ledger.service.refund(entries,
entry_id)` returns a new entry list in which the two entries created by that transfer are offset by
two opposite entries, the original entries remain untouched, and refunding the same transfer twice
raises `ValueError` instead of silently double-refunding.

## 2. Evidence Ledger

| # | Claim | Evidence | Confidence |
|---|---|---|---|
| E1 | A transfer appends two `Entry` records, `<id>-out` and `<id>-in` | `src/ledger/service.py` (`transfer()`) | high |
| E2 | Balances are derived by summing `signed_amount()` per account, never stored | `src/ledger/service.py` (`balance()`), `src/ledger/models.py` | high |
| E3 | `Entry` is a dataclass with `entry_id`, `account`, `amount_cents`, `currency`, `created_at` | `src/ledger/models.py` | high |
| E4 | HTTP errors map `ValueError` → 400 and `InsufficientFunds` → 409 | `src/ledger/main.py` | high |
| E5 | Tests are `unittest` classes and the suite is run with `python -m unittest discover -s tests -v` | `tests/test_service.py`, scanner verification table | high |
| E6 | The service is pure: functions take and return lists, storage lives in `main.py` | `src/ledger/service.py`, `src/ledger/main.py` | medium |

## 3. Assumptions & Unknowns

| ID | Assumption | Why it is safe | How to falsify |
|---|---|---|---|
| A1 | Refunds are full-amount only | No partial-amount concept exists in `Entry` or `transfer()` | grep for `partial` or `refund_amount`; ask the owner |
| A2 | Refunds append new entries rather than deleting originals | `balance()` sums entries; mutation would rewrite history | inspect the stored entry list after a transfer |
| A3 | A refund is identified by the transfer id prefix (`<id>-out` / `<id>-in`) | `transfer()` constructs both ids from one `entry_id` | read `transfer()`; confirm no other id scheme |
| A4 | Currency is inherited from the original entries | `Entry.currency` defaults to `KRW` | check for multi-currency transfers |

**Open questions** (answer before implementation if it changes the design):

- [ ] Should a refund of an already-refunded transfer raise `ValueError` or a dedicated
      `AlreadyRefunded` exception? Recommendation: `ValueError` now, because `main.py` already maps
      it to 400 and no new error type has to be threaded through the HTTP layer.

## 4. Scope

### In scope

- `refund(entries, entry_id)` in `src/ledger/service.py`.
- A `refunded` marker derived from existing entries (no schema change to `Entry`).
- Unit tests for the happy path, double refund, and unknown transfer id.

### Out of scope

- Partial refunds.
- HTTP endpoint changes in `src/ledger/main.py` (a follow-up task).
- Persistence, migrations, or currency conversion.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | add `refund()` and its helper |
| `[NEW] tests/test_refund.py` | CREATE | cover the three refund cases |
| `tests/test_service.py` | READ-ONLY | existing behaviour must not change |

## 6. Implementation Steps

### Step 1 — Add the refund function

- **Files:** `src/ledger/service.py`
- **Change:** add `refund(entries: list[Entry], entry_id: str) -> list[Entry]`. Collect the entries
  whose `entry_id` is `entry_id + "-out"` or `entry_id + "-in"`. If either is missing, raise
  `ValueError(f"unknown transfer: {entry_id}")`. If either `<entry_id>-refund-out` or
  `<entry_id>-refund-in` already exists, raise `ValueError(f"already refunded: {entry_id}")`.
  Otherwise append two entries:
  `<entry_id>-refund-out` with the negative of the original incoming amount on the destination
  account, and `<entry_id>-refund-in` with the original amount on the source account.
- **Why:** E1, E2, A2, A3.
- **Verify:** `python -m unittest discover -s tests -v` stays green; step 2 adds the failing-first
  tests.

### Step 2 — Write the tests

- **Files:** `[NEW] tests/test_refund.py`
- **Change:** three `unittest` cases: refund restores the pre-transfer balances for both accounts;
  a second refund raises `ValueError`; an unknown `entry_id` raises `ValueError`. Follow the import
  style used in `tests/test_service.py` (`sys.path` insertion, then `from ledger...`).
- **Why:** Done Criteria are only checkable through tests; E5 fixes the framework.
- **Verify:** `python -m unittest discover -s tests -v` reports 6 tests passing (3 existing, 3 new).

### Step 3 — Document the rule in code

- **Files:** `src/ledger/service.py`
- **Change:** give `refund()` a docstring stating the full-amount rule and the append-only model,
  matching the existing module docstring tone.
- **Why:** A1 and A2 are assumptions a future reader must be able to check.
- **Verify:** module still imports (`python -c "import sys; sys.path.insert(0,'src'); import ledger.service"`).

## 7. Guardrails

- Do not edit `pyproject.toml` or `requirements.txt`; no new dependency is needed.
- Do not change the signature or behaviour of `balance()`, `balances()`, or `transfer()`.
- Do not rewrite or delete existing entries; refunds are append-only.
- Keep `Entry` unchanged: the refund marker is derived from entry ids, not a new field.
- Do not reformat unrelated code or reorder imports in `tests/test_service.py`.

## 8. Verification

### Commands

```bash
python -m unittest discover -s tests -v
```

### Expected result

- Exit code 0 with 6 tests passing.
- `tests/test_refund.py` contains exactly the three cases in step 2 and all pass.

## 9. Done Criteria

- [ ] `python -m unittest discover -s tests -v` exits 0 with 6 tests passing.
- [ ] Refunding a transfer returns balances equal to the balances before that transfer for both accounts.
- [ ] Refunding the same transfer twice raises `ValueError`.
- [ ] Refunding an unknown transfer id raises `ValueError`.
- [ ] `Entry`, `transfer()`, `balance()`, and `balances()` are unchanged.
- [ ] No dependency was added and no file outside Target Files was modified.

## 10. Rollback

Revert the commit that adds `refund()` and `tests/test_refund.py`; no data or schema migration is
involved, so a plain `git revert` restores the previous behaviour.

## 11. Handoff Notes

The HTTP layer is intentionally untouched. If the follow-up endpoint is requested, `main.py` already
maps `ValueError` to HTTP 400, so it only needs a route and a request schema.
