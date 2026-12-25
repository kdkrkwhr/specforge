# Task Specification: Add the pay endpoint to `orders-api`

> **specforge · Repo-Docs mode** · target: `tests/fixtures/repo_docs_node` · generated: 2026-12-16
>
> Grounding: repository documentation. `README.md`, `AGENTS.md`, and `docs/architecture.md` describe
> the order lifecycle, so the requirements below follow those documents.

## 1. Objective

Customers need to pay for an order. Add a pay step to the API so the storefront can move an order
forward after checkout, and make sure the project still builds and the current tests are green.

**Non-goals:** payment provider integration, refunds.

## 2. Source-of-Truth Ledger

| # | Claim | Source | Confidence |
|---|---|---|---|
| S1 | The lifecycle is `pending -> paid -> shipped -> delivered` | `docs/architecture.md` | high |
| S2 | Errors use `{ error: { code, message } }` | `README.md` | high |
| S3 | A zod schema for the pay request already exists in the route module | `src/routes/orders.ts` | high |
| S4 | The suite runs with `npm test` | `package.json` | high |

## 3. Assumptions & Unknowns

| ID | Assumption | Why it is safe to assume | How to falsify / who decides |
|---|---|---|---|
| A1 | Paying needs no request body | the lifecycle is a status change | ask the owner |
| A2 | The repository layer already stores the new status | it stores the order object | check `repository.save` |

**Open questions:**

- [ ] Is a receipt required for accounting?

## 4. Scope

### In scope

- The pay endpoint and its handling.
- A schema for the request.
- Tests that keep the suite green.

### Out of scope

- Provider integration.
- Refunds.

## 5. Target Files

| Path | Action | Purpose |
|---|---|---|
| `src/routes/orders.ts` | MODIFY | pay endpoint, validation schema, and the transition rule |
| `src/orders/service.ts` | MODIFY | store the paid status |
| `[NEW] tests/pay.test.ts` | CREATE | cover the endpoint |

## 6. Implementation Steps

### Step 1 — Add the endpoint and the rule

- **Files:** `src/routes/orders.ts`, `src/orders/service.ts`
- **Change:** add `ordersRouter.post("/:id/pay", ...)`, define the zod schema for the request in the
  route module next to `createSchema`, and apply the `pending` to `paid` rule inside the handler so
  the transition sits where the request arrives.
- **Why:** S1, S2, S3.
- **Verify:** `npm run build` succeeds.

### Step 2 — Add the test

- **Files:** `[NEW] tests/pay.test.ts`
- **Change:** a Jest case that pays a pending order and expects it to come back paid.
- **Why:** S4.
- **Verify:** `npm test` succeeds.

## 7. Guardrails

- Do not edit `package-lock.json`.
- Do not rename existing response fields.
- Keep the endpoint consistent with the existing routes.

## 8. Verification

### Commands

```bash
npm run build
npm test
```

### Expected result

- The build succeeds.
- The suite reports no failures.

## 9. Done Criteria

- [ ] `npm run build` succeeds.
- [ ] `npm test` reports no failures.
- [ ] The endpoint behaves sensibly when the same order is paid twice.
- [ ] The pay flow was exercised once by hand against the dev server.

## 10. Rollback

Revert the commit.

## 11. Handoff Notes

Ship it behind the existing route group so the storefront can start calling it when ready.
