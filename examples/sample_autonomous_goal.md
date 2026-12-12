# Goal: Reverse a transfer exactly once

## 1. Objective

Add full refunds to the sample Python ledger. A refund restores both balances and preserves
the original entries. Run commands from the ledger project root.

### Assumptions and evidence

- In `src/ledger/service.py`, `transfer()` appends a debit and a credit with the same ID prefix.
  Assume transfer IDs are unique and reserve the suffixes `-refund-out` and `-refund-in`.
  Stop for clarification if stored IDs collide with these suffixes.
- `src/ledger/models.py` stores amounts in cents. Assume full refunds in the original currency.
  Ask before supporting partial refunds or currency conversion.

## 2. Success metrics

Run `python -m unittest discover -s tests -v` after each milestone. The baseline is the three
tests in `tests/test_service.py`. The target is six passing tests with zero skips.

### Done Criteria

- [ ] Transfer 400 cents from Kim (1000) to Lee (0). A refund restores 1000 and 0, adds two
      compensating entries and leaves all input entries intact.
- [ ] A second refund and an unknown transfer ID each raise `ValueError` without appending entries.
- [ ] The full suite reports six tests and exits with code 0.

## 3. Scope and constraints

Limit changes to the service function and its tests. Keep the HTTP API, entry model, dependencies
and existing tests intact. Stop after six iterations or 24 hours, whichever comes first.

## 4. Autonomy boundaries

Run local tests and edit only the files allowed below. Ask before any network access, dependency
changes, commit or push.

## 5. Target Files

| Path | Access | Purpose |
|---|---|---|
| `src/ledger/service.py` | MODIFY | Implement `refund(entries, entry_id)` |
| `[NEW] tests/test_refund.py` | CREATE | Add three independent test cases |
| `tests/test_service.py` | READ-ONLY | Follow its import and fixture conventions |

## 6. Milestones

1. **Reverse a transfer.** Add the balance restoration test. Return a new list with the two
   opposite entries, retaining the original currency. Expect four passing tests.
2. **Reject duplicates.** Check for either refund suffix before writing. Add a repeat request
   test. Expect five passing tests.
3. **Reject unknown IDs.** Require both original entries. Test a missing ID and expect six
   passing tests.

## 7. Loop protocol

Read the current diff. Add one failing test for the next milestone, make the smallest change
that passes it, then run the full suite. Record the result before continuing.

## 8. Stop conditions

Report success once all Done Criteria pass. Stop on a scope conflict, an unexpected baseline,
two iterations without progress, or either budget limit. Report the last failing command and
the outstanding milestone if blocked.

## 9. Progress log

Keep the log in the agent session. Record the iteration number, files changed, command,
exit code and test count after each run.

## 10. Final report

Include the outcome, changed paths, final test output and any unresolved assumptions.
