"""Core data structures shared across modules."""

from dataclasses import dataclass

INCOME = "income"
EXPENSE = "expense"
KINDS = (INCOME, EXPENSE)


@dataclass
class Transaction:
    """A single income or expense entry.

    Monetary amounts are stored as integer cents rather than floats to avoid
    binary floating-point rounding drift during aggregation.
    """

    kind: str
    amount_cents: int
    date: str  # ISO 8601 format: YYYY-MM-DD
    category: str
    description: str = ""
    id: int | None = None
