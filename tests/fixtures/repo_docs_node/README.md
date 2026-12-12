# orders-api

REST API that owns order lifecycle for the storefront.

## Getting started

```bash
npm install
npm run dev
```

## Endpoints

- `GET /orders/:id` — read one order
- `POST /orders` — create an order
- `POST /orders/:id/cancel` — cancel an order before it ships

## Architecture

- `src/index.ts` boots the HTTP server.
- `src/routes/orders.ts` holds request parsing and response shaping.
- `src/orders/repository.ts` is the only module allowed to touch storage.

## Testing

Run `npm test`. Tests live in `tests/` and use an in-memory repository.

## Conventions

- Keep route handlers thin; business rules belong in `src/orders/service.ts`.
- Errors are returned as `{ error: { code, message } }` with a 4xx/5xx status.
