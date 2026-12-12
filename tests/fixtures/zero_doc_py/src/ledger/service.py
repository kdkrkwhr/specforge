"""Pure ledger rules: balances and transfers."""

from __future__ import annotations

from collections import defaultdict

from .models import Entry


class InsufficientFunds(Exception):
    """Raised when a transfer would drive an account below zero."""


def balance(entries: list[Entry], account: str) -> int:
    total = 0
    for entry in entries:
        if entry.account == account:
            total += entry.signed_amount()
    return total


def balances(entries: list[Entry]) -> dict[str, int]:
    totals: dict[str, int] = defaultdict(int)
    for entry in entries:
        totals[entry.account] += entry.signed_amount()
    return dict(totals)


def transfer(entries: list[Entry], source: str, destination: str, amount_cents: int, entry_id: str) -> list[Entry]:
    if amount_cents <= 0:
        raise ValueError("amount_cents must be positive")
    if balance(entries, source) < amount_cents:
        raise InsufficientFunds(source)
    out = Entry(entry_id=f"{entry_id}-out", account=source, amount_cents=-amount_cents)
    incoming = Entry(entry_id=f"{entry_id}-in", account=destination, amount_cents=amount_cents)
    return [*entries, out, incoming]
