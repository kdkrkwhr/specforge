"""HTTP entry point (FastAPI)."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .models import Entry
from .service import InsufficientFunds, balance, transfer

app = FastAPI(title="ledger-service")
ENTRIES: list[Entry] = []


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/accounts/{account}/balance")
def get_balance(account: str) -> dict[str, int | str]:
    return {"account": account, "balance_cents": balance(ENTRIES, account)}


@app.post("/transfers")
def post_transfer(source: str, destination: str, amount_cents: int, entry_id: str) -> dict[str, int]:
    try:
        global ENTRIES
        ENTRIES = transfer(ENTRIES, source, destination, amount_cents, entry_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except InsufficientFunds as exc:
        raise HTTPException(status_code=409, detail=f"insufficient funds: {exc}") from exc
    return {"balance_cents": balance(ENTRIES, source)}
