"""Domain models for the ledger service."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Entry:
    entry_id: str
    account: str
    amount_cents: int
    currency: str = "KRW"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def signed_amount(self) -> int:
        return self.amount_cents
