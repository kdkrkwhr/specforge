# Agent instructions

- Never edit `package-lock.json` by hand; run `npm install` to update it.
- Do not commit generated `dist/` output.
- Every route change needs a matching test under `tests/`.
- Public API responses must stay backward compatible; add fields, never rename them.
