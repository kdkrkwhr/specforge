# Architecture

## Layers

1. `src/routes` — HTTP boundary, validation with zod.
2. `src/orders/service.ts` — order rules (state machine, cancellation window).
3. `src/orders/repository.ts` — storage adapter, swappable for tests.

## Order state machine

`pending -> paid -> shipped -> delivered`, with `cancelled` reachable from `pending` and `paid`.

## Cancellation window

An order can be cancelled until it is shipped. After shipping, cancellation is rejected with `409`.
