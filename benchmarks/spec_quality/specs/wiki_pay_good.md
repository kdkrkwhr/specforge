# Task Specification: Add the pay transition to `orders-api`

> **specforge · Repo-Docs mode** · target: `tests/fixtures/repo_docs_node` · generated: 2026-12-16
>
> Grounding: the repository documentation is the source of truth. `README.md`, `AGENTS.md`, and
> `docs/architecture.md` exist and carry the order state machine and the layering rules, so every
> requirement below cites a heading or a line of code.

## 1. Objective

Let the storefront mark a pending order as paid. After this task, `POST /orders/:id/pay` moves an
order from `pending` to `paid`, returns the updated order with status `paid`, and refuses the
transition from any other state with the documented error envelope and status code.

**Non-goals:** payment-provider integration, refunds, partial payments.

## 2. Source-of-Truth Ledger

| # | Claim | Source | Confidence |
|---|---|---|---|
| S1 | The state machine is `pending -> paid -> shipped -> delivered`; `cancelled` is reachable from `pending` and `paid` | `docs/architecture.md` ("Order state machine") | high |
| S2 | Business rules belong in `src/orders/service.ts`; route handlers stay thin | `README.md` ("Conventions", line 30), `AGENTS.md` line 5-6 | high |
| S3 | Errors are returned as `{ error: { code, message } }` with a 4xx/5xx status | `README.md` ("Conventions", line 31) | high |
| S4 | `cancelOrder()` already returns a discriminated `{ ok, status, code, message }` result the route maps to JSON | `src/orders/service.ts:24-39`, `src/routes/orders.ts:31-37` | high |
| S5 | Route tests use Jest with an in-memory repository; `npm test` runs them | `package.json:10`, `tests/orders.test.ts:1-24` | high |
| S6 | Public API responses must stay backward compatible: add fields, never rename them | `AGENTS.md` line 6 | high |

## 3. Assumptions & Unknowns

| ID | Assumption | Why it is safe to assume | How to falsify / who decides |
|---|---|---|---|
| A1 | `paid` needs no payload (no amount, no provider reference) | the state machine treats it as a pure status transition (S1) | ask the product owner whether a receipt is stored |
| A2 | Only `pending` may become `paid`; `cancelled` stays terminal | S1 lists `paid` only after `pending` | confirm with the owner before shipping |
| A3 | No new dependency is required | zod and express already cover validation and routing | `git diff package.json` must stay empty |

**Open questions:**

- [ ] Should paying a `cancelled` order return `409` with code `invalid_transition`, or a dedicated
      `already_cancelled` code? Recommendation: a single `invalid_transition` code, because the
      cancel path already uses specific codes for its own cases and a new generic one keeps the pay
      contract small.

## 4. Scope

### In scope

- `payOrder(id)` in `src/orders/service.ts`.
- `POST /orders/:id/pay` in `src/routes/orders.ts`, mapped through the existing error envelope.
- Jest cases for the success path and both rejection paths.

### Out of scope

- Payment provider calls, receipts, webhooks.
- Changes to `getOrder`, `createOrder`, or `cancelOrder` behaviour.
- Database work: the repository stays the in-memory adapter.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/orders/service.ts` | MODIFY | add `payOrder()` next to `cancelOrder()` |
| `src/routes/orders.ts` | MODIFY | add the `POST /:id/pay` handler |
| `[NEW] tests/pay.test.ts` | CREATE | cover success, wrong state, unknown id |
| `tests/orders.test.ts` | READ-ONLY | existing cancellation behaviour must not change |

## 6. Implementation Steps

### Step 1 — Add `payOrder()`

- **Files:** `src/orders/service.ts`
- **Change:** export `payOrder(id: string)` with the same result union shape as `cancelOrder()`
  (S4). Return `{ ok: false, status: 404, code: "not_found", message: "order not found" }` when the
  order is absent; `{ ok: false, status: 409, code: "invalid_transition", message: "cannot pay a
  <status> order" }` when the current status is anything other than `pending`; otherwise set
  `status = "paid"`, save through `repository.save()`, and return `{ ok: true, order }`.
- **Why:** S1, S4, A2.
- **Verify:** `npx tsc --noEmit` reports no error in `src/orders/service.ts`.

### Step 2 — Add the route

- **Files:** `src/routes/orders.ts`
- **Change:** register `ordersRouter.post("/:id/pay", ...)` that calls `payOrder(req.params.id)` and
  replies with `res.status(result.status).json({ error: { code: result.code, message: result.message } })`
  on failure and `res.json(result.order)` on success, mirroring the cancel handler at
  `src/routes/orders.ts:31-37`. Keep the handler free of business rules (S2).
- **Why:** S2, S3.
- **Verify:** `npx tsc --noEmit` still passes and the response body keeps the `{ error: { code, message } }`
  shape.

### Step 3 — Cover the rules and the route

`AGENTS.md` line 5 requires a matching test under `tests/` for every route change, so this step adds
both the rule cases and one case that goes through the router.

- **Files:** `[NEW] tests/pay.test.ts`
- **Change:** four Jest cases in the style of `tests/orders.test.ts`. Service level: paying a pending
  order yields `status: "paid"`; paying an order in `shipped`, `delivered`, or `cancelled` yields
  `ok: false` with status 409 and code `invalid_transition` (one case looping over the three
  statuses); paying an unknown id yields `ok: false` with status 404. Route level: mount
  `ordersRouter` from `src/routes/orders.ts` on a fresh `express()` app, listen on port `0`, and send
  `POST /:id/pay` with `node:http`. That case asserts the wire contract the objective names: `200` with
  `status: "paid"` for a pending order, and `409` with body `{"error":{"code":"invalid_transition"}}`
  for a shipped one. No new dependency is needed: `express` and `node:http` are already present.
- **Why:** S5 and the `AGENTS.md` route-test rule; a service-only test cannot prove the route is wired.
- **Verify:** `npm test` reports 6 passing tests (2 existing, 4 new).

## 7. Guardrails

- Never edit `package-lock.json`; if a dependency were needed it would be regenerated with `npm install`, and A3 says none is.
- Do not change the shape of existing responses, only add the new route (S6).
- Do not put order rules in the route handler (S2).
- Do not touch `src/orders/repository.ts`: the in-memory adapter is enough for this task.
- Do not add a `receipt` or `paidAt` field: the objective does not ask for one.

## 8. Verification

### Commands

```bash
npm test
npx tsc --noEmit
```

### Expected result

- `npm test`: 6 passed, 0 failed.
- `npx tsc --noEmit`: exit code 0.

## 9. Done Criteria

- [ ] `npm test` exits 0 with 6 passing tests, including the four new cases in `tests/pay.test.ts`.
- [ ] `POST /orders/:id/pay` on a `pending` order responds `200` with `status: "paid"` and the same
      order id, and the same call on a shipped order answers `409` with the body
      `{"error":{"code":"invalid_transition","message":"..."}}`, both asserted through the router
      mounted in `tests/pay.test.ts`.
- [ ] `POST /orders/:id/pay` on a `pending` order responds `200` with `status: "paid"` and the same
      order id.
- [ ] The same call on an order in `shipped`, `delivered`, or `cancelled` responds `409` with
      `{ error: { code: "invalid_transition" } }`.
- [ ] The same call on an unknown id responds `404` with `{ error: { code: "not_found" } }`.
- [ ] `cancelOrder()` and `createOrder()` behaviour is unchanged: the two existing cases still pass.
- [ ] `git diff --stat` touches only the three Target Files.

## 10. Rollback

Revert the commit; the route and the service function are additive, so the previous API surface
returns unchanged and no stored data is affected.

## 11. Handoff Notes

The `paid` status already exists in the `OrderStatus` union, so no type change is required. If a
payment provider is added later, the transition stays in `payOrder()` and the route does not change.
