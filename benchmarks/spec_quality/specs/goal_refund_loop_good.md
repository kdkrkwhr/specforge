# Goal: Reverse a transfer exactly once, with tests, invariants, and an HTTP surface

> **specforge · Autonomous goal** · target: `tests/fixtures/zero_doc_py` · generated: 2026-12-16
>
> Grounding: code only. Three milestones, each with its own verification command and stop
> condition, so a loop cannot drift into unrelated refactoring.

## 1. Objective

Make a bookkeeping transfer reversible. When the loop stops, `ledger.service.refund()` reverses a
transfer exactly once, the invariants that make double refunds impossible are locked by seeded
random tests, and the HTTP layer can refund through `POST /transfers/{entry_id}/refund` with the
status codes in M3.

### Assumptions and evidence

| ID | Assumption / claim | Evidence | How to falsify |
|---|---|---|---|
| E1 | A transfer appends `<id>-out` and `<id>-in` entries with opposite signs | `src/ledger/service.py:34-36` | read `transfer()` |
| E2 | Balances are derived by summing entries, never stored | `src/ledger/service.py:14-26` | read `balance()` |
| E3 | `ValueError` maps to HTTP 400 and `InsufficientFunds` to 409 | `src/ledger/main.py:29-32` | read the exception handlers |
| E4 | No exception is raised today for an unknown transfer id: `transfer()` never looks up an existing id | `src/ledger/service.py:29-36` | read `transfer()` |
| A1 | Refunds are full-amount only | no partial-amount concept exists in `Entry` | grep for amount variants; ask the owner |
| A2 | Refunds are identified by the id prefix (`<entry_id>-refund-out`) | `transfer()` derives ids from one `entry_id` (E1) | confirm no other id scheme appears |

## 2. Success Metrics

| Metric | Target |
|---|---|
| Refund correctness | a refund restores both pre-transfer balances (M1 test) |
| Double-refund safety | a second refund raises `ValueError` and mutates nothing (M1, M2) |
| Invariant coverage | 20 seeded random transfer/refund sequences keep total balance constant (M2) |
| HTTP contract | 200 on success, 400 on a repeat refund, 404 on an unknown transfer (M3) |

### Done Criteria

- [ ] `python -m unittest discover -s tests -v` exits 0 with at least 9 tests, 0 failures and no skip in `tests/test_refund_api.py`.
- [ ] `refund(entries, "t1")` restores both accounts to their pre-transfer balances and the returned
      list ends with `t1-refund-out` and `t1-refund-in`, as asserted in `tests/test_refund.py`.
- [ ] `refund(entries, "t1")` twice raises `ValueError` and the second call leaves the list identical.
- [ ] `refund(entries, "missing")` raises `KeyError`.
- [ ] A 20-sequence seeded invariant test passes on the committed seed `20261216`.
- [ ] `POST /transfers/{entry_id}/refund` answers `200`, `400`, and `404` as listed in M3, asserted by a
      test that ran rather than skipped.
- [ ] `git status --porcelain` lists only the five Target Files.

## 3. Scope and constraints

- In scope: `refund()` in the service, its tests, a seeded invariant test, and the refund route.
- Out of scope: partial refunds, persistence, currency conversion, authentication.
- No new dependency. `pyproject.toml` and `requirements.txt` are read-only.

## 4. Autonomy Boundaries

- The loop may edit only the Target Files below.
- The loop may add tests and may refactor `refund()` internals; it may not change `transfer()`,
  `balance()`, `balances()`, or `Entry`.
- A milestone that is still failing after 3 iterations stops the loop and writes the failure into the
  Final Report instead of widening the change.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | `refund()` and one private helper |
| `src/ledger/main.py` | MODIFY | refund route in M3 |
| `[NEW] tests/test_refund.py` | CREATE | M1 cases |
| `[NEW] tests/test_refund_invariants.py` | CREATE | M2 seeded sequences |
| `[NEW] tests/test_refund_api.py` | CREATE | M3 route contract, skips without FastAPI |

## 6. Milestones

### M1 — Refund in the service

- **Objective:** `refund(entries, entry_id)` returns a new list with two offsetting entries.
- **Files:** `src/ledger/service.py`, `[NEW] tests/test_refund.py`
- **Done when:**
  - `refund()` raises `KeyError(f"unknown transfer: {entry_id}")` when either original entry is missing. `KeyError` is the "not here" signal, so the route can answer 404 without guessing from the message (E4).
  - `refund()` raises `ValueError(f"already refunded: {entry_id}")` when a refund entry exists.
  - Three `unittest` cases cover success (balances restored, two offsetting entries appended), repeat, and unknown id.
  - New test files bootstrap imports the way `tests/test_service.py:1-8` does (`sys.path.insert` of
    `src`), because the package is not installed; do not change the project configuration for it.
- **Verify:** `python -m unittest discover -s tests -v` reports 6 tests, 0 failures.
- **Stop if:** the same stderr appears in 3 consecutive iterations.

### M2 — Lock the invariants

- **Objective:** prove the rules with seeded random sequences instead of more examples.
- **Files:** `[NEW] tests/test_refund_invariants.py`
- **Done when:**
  - `random.Random(20261216)` drives 20 sequences of 5 to 20 operations over two accounts.
  - Each sequence asserts that the sum of all balances is unchanged after any mix of transfers and refunds.
  - Each sequence asserts that refunding an already-refunded transfer raises `ValueError`.
- **Verify:** `python -m unittest discover -s tests -v` reports 8 tests, 0 failures.
- **Stop if:** a failure points at `transfer()` behaviour rather than `refund()`; report it, do not edit `transfer()`.

### M3 — Refund over HTTP

- **Objective:** expose the refund through the existing FastAPI app.
- **Files:** `src/ledger/main.py`, `[NEW] tests/test_refund_api.py`
- **Done when:**
  - `POST /transfers/{entry_id}/refund` returns `200` with the new balance, `400` with the `ValueError`
    message on a repeat refund, and `404` when the transfer does not exist (a `KeyError` from `refund()`).
  - The route calls `refund()` directly and repeats no rule from the service: `except KeyError` → 404,
    `except ValueError` → 400, in the same shape as the handlers at `src/ledger/main.py:29-32`.
  - `tests/test_refund_api.py` asserts all three responses with `fastapi.testclient.TestClient`.
    FastAPI is already declared in `pyproject.toml:6-10`, so installing it with
    `python -m pip install fastapi` adds nothing to the project files; the milestone is done only when
    that test **runs**, and a skip means the loop installs the dependency and tries again.
  - The test seeds the ledger by calling `transfer()` on an empty list inside the test itself; it does
    not add a seeding endpoint and does not touch `transfer()` in the service.
- **Verify:** `python -m unittest discover -s tests -v` reports 9 tests, 0 failures, 0 skips.
- **Stop if:** `python -m pip install fastapi` fails twice; record the error and leave M3 unfinished
  rather than reporting it done.

## 7. Loop Protocol

For each milestone, in order: read the current file, make the smallest change that satisfies the
milestone's Done when list, run its Verify command, and append one row to the Progress Log. A pass
advances to the next milestone. A failure returns to reading the failing test, never to rewriting the
whole module, and counts as one iteration against that milestone.

## 8. Stop Conditions

- Success: all three milestones verified and the Done Criteria all ticked.
- Budget: 3 iterations per milestone, 9 in total.
- Blocker: a change would be needed in a file outside Target Files, or in `pyproject.toml`.
- On any stop other than success, revert the incomplete milestone with `git checkout -- <file>` and
  record the failing command and its output.

## 9. Progress Log

| iter | milestone | change | command | result |
|---|---|---|---|---|
| 1 | M1 | | `python -m unittest discover -s tests -v` | |

## 10. Final Report

State, per milestone: verified or stopped, the command and its exit code, and the exact `ValueError`
and `KeyError` messages the tests assert. List any assumption from A1 or A2 that the implementation
contradicted.
