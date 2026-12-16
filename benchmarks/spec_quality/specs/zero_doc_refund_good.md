# Task Specification: Add transfer refunds to `ledger-service`

> **specforge · Zero-Doc mode** · target: `tests/fixtures/zero_doc_py` · generated: 2026-12-16
>
> Grounding: code only. The project has `pyproject.toml`, `src/ledger/`, and `tests/test_service.py`
> but no README, `docs/`, or `AGENTS.md`. Every claim below is cited from the code or listed as an
> assumption with a way to falsify it.

## 1. Objective

Let an operator reverse a bookkeeping transfer. After this task, `ledger.service.refund(entries,
entry_id)` returns a new entry list in which the two entries created by that transfer are offset by
two opposite entries, the original entries stay untouched, and a second refund of the same transfer
raises `ValueError` instead of double-refunding silently.

**Non-goals:** HTTP surface changes, partial refunds, persistence.

## 2. Evidence Ledger

| # | Claim | Evidence | Confidence |
|---|---|---|---|
| E1 | A transfer appends `<id>-out` and `<id>-in` entries with the same amount and opposite signs | `src/ledger/service.py:34-36` | high |
| E2 | Balances are derived by summing `signed_amount()` per account and are never stored | `src/ledger/service.py:14-26` | high |
| E3 | `Entry` carries `entry_id`, `account`, `amount_cents`, `currency`, `created_at` and no refund field | `src/ledger/models.py:9-18` | high |
| E4 | `transfer()` rejects a non-positive amount with `ValueError` and an overdraft with `InsufficientFunds` | `src/ledger/service.py:30-33` | high |
| E5 | Tests are `unittest` classes run with `python -m unittest discover -s tests -v` | `tests/test_service.py:11-24`, `pyproject.toml:12-13` | high |

## 3. Assumptions & Unknowns

| ID | Assumption | Why it is safe to assume | How to falsify / who decides |
|---|---|---|---|
| A1 | Refunds are full-amount only | `Entry` and `transfer()` have no partial-amount concept | grep for `amount` variants in `src/ledger`; ask the owner |
| A2 | Refunds append offsetting entries rather than deleting the originals | `balance()` sums entries, so deletion would rewrite history | inspect the entry list after a transfer |
| A3 | A transfer is identified by its id prefix (`<id>-out` / `<id>-in`) | `transfer()` derives both ids from one `entry_id` (E1) | confirm no other id scheme is introduced |

**Open questions** (answer before implementation if it changes the design):

- [ ] Should a repeat refund raise `ValueError` or a dedicated exception? Recommendation:
      `ValueError`, because `src/ledger/main.py:29-32` already maps it to HTTP 400 and no new error
      type has to be threaded through the layer.

## 4. Scope

### In scope

- `refund(entries, entry_id)` in `src/ledger/service.py`, plus one private helper if it keeps the
  function under 25 lines.
- Unit tests for the happy path, the double refund, and an unknown transfer id.

### Out of scope

- HTTP route for refunds (a follow-up task; `main.py` is read-only here).
- Partial refunds, currency conversion, persistence, schema migration.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | add `refund()` |
| `[NEW] tests/test_refund.py` | CREATE | cover the three refund cases |
| `tests/test_service.py` | READ-ONLY | existing behaviour must not change |

## 6. Implementation Steps

### Step 1 — Add `refund()`

- **Files:** `src/ledger/service.py`
- **Change:** add `refund(entries: list[Entry], entry_id: str) -> list[Entry]`. Find the entries whose
  `entry_id` equals `entry_id + "-out"` and `entry_id + "-in"`. If either is missing, raise
  `ValueError(f"unknown transfer: {entry_id}")`. If `entry_id + "-refund-out"` or
  `entry_id + "-refund-in"` already exists, raise `ValueError(f"already refunded: {entry_id}")`.
  Otherwise return `[*entries, refund_out, refund_in]`, where `refund_out` is an `Entry` on the
  destination account with `amount_cents` equal to the negative of the original incoming amount (the
  mirror image of `<id>-in`), and `refund_in` is an `Entry` on the source account with the original
  positive amount (the mirror of `<id>-out`). Together they cancel the transfer instead of repeating
  it. Both entries use the ids `f"{entry_id}-refund-out"` and `f"{entry_id}-refund-in"`.
- **Why:** E1-E4, A2, A3.
- **Verify:** `python -m unittest discover -s tests -v` still reports the three existing tests green.

### Step 2 — Write the tests

- **Files:** `[NEW] tests/test_refund.py`
- **Change:** three `unittest` cases following the import style of `tests/test_service.py:1-8`:
  a refund restores both pre-transfer balances and appends exactly two entries
  (`t1-refund-out`, `t1-refund-in`) while the original entries stay untouched; a second refund of the
  same transfer raises `ValueError`; an unknown `entry_id` raises `ValueError`.
- **Why:** the Done Criteria are only checkable through these tests (E5).
- **Verify:** `python -m unittest discover -s tests -v` reports 6 tests, 0 failures.

## 7. Guardrails

- Do not edit `pyproject.toml` or `requirements.txt`; no dependency is needed.
- Do not change the signature or behaviour of `transfer()`, `balance()`, or `balances()`.
- Never delete or rewrite existing entries: refunds are append-only (A2).
- Keep `Entry` unchanged. The refund marker is derived from entry ids, not a new field.
- Do not reformat unrelated code in `tests/test_service.py`.

## 8. Verification

### Commands

```bash
python -m unittest discover -s tests -v
git status --porcelain
```

### Expected result

- Exit code 0 with 6 tests passing and 0 failures.
- `tests/test_refund.py` holds exactly the three cases from step 2.
- `git status --porcelain` lists only `src/ledger/service.py` and `tests/test_refund.py`.

## 9. Done Criteria

- [ ] `python -m unittest discover -s tests -v` exits 0 with 6 tests passing.
- [ ] After a refund of transfer `t1`, `result = refund(entries, "t1")` leaves
      `balance(result, source)` and `balance(result, destination)` equal to the values they had before
      `t1`, and the total of both balances is unchanged again.
- [ ] The refunded list is `len(entries) + 2` long, ends with entries `t1-refund-out` and
      `t1-refund-in`, and the two original `t1` entries are unchanged.
- [ ] `refund(entries, "t1")` called twice raises `ValueError` and leaves the entry list unchanged.
- [ ] `refund(entries, "missing")` raises `ValueError`.
- [ ] `transfer()`, `balance()`, `balances()`, and `Entry` keep their current signature and behaviour:
      the three existing tests in `tests/test_service.py` still pass without edits.
- [ ] `git status --porcelain` lists only `src/ledger/service.py` and `tests/test_refund.py`.

## 10. Rollback

Revert the commit that adds `refund()` and `tests/test_refund.py`. No migration or stored data is
involved, so `git revert` restores the previous behaviour.

## 11. Handoff Notes

The HTTP layer is intentionally untouched; `main.py` already maps `ValueError` to 400, so a later
endpoint only needs a route and a request schema.
