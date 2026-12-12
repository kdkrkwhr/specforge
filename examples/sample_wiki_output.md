# Task Specification: Record a cancellation reason on `orders-api`

> **specforge · SSoT-grounded mode** · target: `tests/fixtures/repo_docs_node` · generated: 2026-12-12
>
> Source of truth: `AGENTS.md`, `README.md`, `docs/architecture.md` in the repository, plus the
> observed behaviour in `src/orders/service.ts`. Requirements without a citation are not in this
> spec.

## 1. Objective

Let a customer state why an order was cancelled, and give support the reason back on the order.
After this task, `cancelOrder(id, reason?)` stores an optional `cancellationReason` on the order,
`POST /orders/:id/cancel` accepts `{ "reason": string }`, and the order JSON returned by the API
contains the new field. Existing fields, status codes, and error shapes do not change.

## 2. Source-of-Truth Ledger

| ID | Requirement | Source | Quote / evidence | Priority |
|---|---|---|---|---|
| R1 | Cancellation is allowed only before the order ships | `docs/architecture.md#cancellation-window` | "An order can be cancelled until it is shipped." | must |
| R2 | Cancelling a shipped order returns HTTP 409 | `docs/architecture.md#cancellation-window` | "After shipping, cancellation is rejected with `409`." | must |
| R3 | Cancellation moves the order to the `cancelled` state | `docs/architecture.md#order-state-machine` | "`cancelled` reachable from `pending` and `paid`" | must |
| R4 | Every route change ships with a matching test | `AGENTS.md` | "Every route change needs a matching test under tests/." | must |
| R5 | Responses are additive only | `AGENTS.md` | "Public API responses must stay backward compatible; add fields, never rename them." | must |
| R6 | Errors use the documented envelope | `README.md#conventions` | "Errors are returned as `{ error: { code, message } }` with a 4xx/5xx status." | must |
| R7 | Current implementation rejects shipped and already-cancelled orders with 409 | `src/orders/service.ts` | `cancelOrder()` returns `already_shipped` / `already_cancelled` with status 409 | high |

## 3. Doc Conflicts & Drift

| Conflict | Doc says | Code does | Decision | Decided by |
|---|---|---|---|---|
| Cancellation reason is not documented | Nothing about a reason field | No reason field today | Add an optional field; do not make it required | Derived from R5 (additive only) |
| State machine omits a cancellation timestamp | Only `cancelled` state | No timestamp | Not added in this task; listed as a follow-up | Scope decision, this spec |

Rules of precedence applied: code and tests win over docs for current behaviour; `AGENTS.md`
constraints win over convenience. Any stale doc touched by this change is updated in the same
commit (R4).

## 4. Assumptions & Unknowns

| ID | Assumption | Basis | Impact if wrong |
|---|---|---|---|
| A1 | `reason` is optional; omitting it keeps today's behaviour | R5, no existing clients send it | Making it required would break existing callers |
| A2 | An empty string is treated the same as omitted | Keeps validation simple | A client expecting `""` to be stored would see `undefined` |
| A3 | The reason is not exposed to unauthenticated listing endpoints | No such endpoint exists in this repo | Would need a field-level projection change |

**Open questions:**

- [ ] Should a cancelled order keep the reason when re-opened? Recommendation: out of scope; there
      is no re-open transition in `docs/architecture.md`.

## 5. Scope

### In scope

- Optional `reason` on `cancelOrder` and on the cancel route.
- `cancellationReason` field in the order response and the `Order` type.
- Tests for: reason stored, reason omitted, reason too long, shipped order still 409.
- `docs/architecture.md` updated with the new field.

### Out of scope

- Partial cancellation, refunds, reason taxonomies or enums.
- Authentication or authorization changes.
- Renaming or reordering existing response fields.

## 6. Target Files

| Path | Action | Purpose | Requirement |
|---|---|---|---|
| `src/orders/service.ts` | MODIFY | accept and store an optional reason | R1, R3, R5 |
| `src/routes/orders.ts` | MODIFY | parse and validate the request body | R2, R6 |
| `tests/orders.test.ts` | MODIFY | keep existing cases green | R4 |
| `[NEW] tests/cancel-reason.test.ts` | CREATE | reason-specific cases | R4 |
| `docs/architecture.md` | MODIFY | document `cancellationReason` | R4 |

## 7. Implementation Steps

### Step 1 — Extend the domain function

- **Files:** `src/orders/service.ts`
- **Change:** add `reason?: string` to `cancelOrder`. When the cancellation succeeds, set
  `order.cancellationReason = reason` if `reason` is a non-empty string; otherwise leave the field
  absent. Do not change the returned union shape or any status code.
- **Satisfies:** R1, R3, R5.
- **Verify:** `npx tsc --noEmit` reports no errors.

### Step 2 — Accept and validate the body at the route

- **Files:** `src/routes/orders.ts`
- **Change:** parse `req.body` with a zod schema `{ reason: z.string().max(200).optional() }`. On a
  parse failure respond `400` with `{ error: { code: "invalid_reason", message: <zod message> } }`.
  Pass `reason` through to `cancelOrder`. Keep the existing 404/409 responses untouched.
- **Satisfies:** R2, R6.
- **Verify:** `npm test` stays green before the new tests are added.

### Step 3 — Add the tests

- **Files:** `[NEW] tests/cancel-reason.test.ts`
- **Change:** four cases using the in-memory repository: reason is stored and returned; omitted
  reason leaves the field absent; a 201-character reason yields `400 invalid_reason`; a shipped
  order still yields `409 already_shipped`. Follow the existing `beforeEach(() =>
  repository.clear())` pattern from `tests/orders.test.ts`.
- **Satisfies:** R4.
- **Verify:** `npm test` reports the four new cases passing.

### Step 4 — Update the architecture note

- **Files:** `docs/architecture.md`
- **Change:** in "Cancellation window", state that the cancel request may carry an optional
  `reason` stored as `cancellationReason`, and that it is at most 200 characters.
- **Satisfies:** R4, keeps the doc from drifting.
- **Verify:** heading structure is unchanged; only the paragraph is extended.

## 8. Guardrails

- Never hand-edit `package-lock.json`; if dependencies change, regenerate with `npm install`
  (they do not need to change for this task).
- Do not commit `dist/`; it is generated by `npm run build`.
- Keep route handlers thin: validation in the route, rules in `src/orders/service.ts`.
- Do not rename or remove existing response fields; only add `cancellationReason`.
- Do not reformat `tests/orders.test.ts`; add imports only if required.

## 9. Verification

### Commands

```bash
npm test
npm run build
npx tsc --noEmit
```

### Expected result

- `npm test` exits 0 with the existing cases plus four new ones.
- `npm run build` and `npx tsc --noEmit` exit 0 with no diagnostics.

## 10. Done Criteria

- [ ] `npm test` exits 0; the four cases in `tests/cancel-reason.test.ts` pass.
- [ ] `POST /orders/:id/cancel` with `{"reason": "changed my mind"}` returns the order with
      `cancellationReason` set to that string.
- [ ] The same request without a body leaves `cancellationReason` absent from the response.
- [ ] A reason longer than 200 characters returns 400 with `code: "invalid_reason"`.
- [ ] Cancelling a shipped order still returns 409 with `code: "already_shipped"`.
- [ ] `npx tsc --noEmit` exits 0 and no existing test was modified to accept a renamed field.
- [ ] `docs/architecture.md` describes the new field.

## 11. Handoff Notes

The repository has no authentication layer, so the reason is stored as given. If support tooling
later needs the reason on a listing endpoint, reopen the scope with a field projection decision
rather than widening this change.
