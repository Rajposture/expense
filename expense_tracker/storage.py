"""SQLite persistence layer.

All SQL statements are isolated in this module and use bound parameters.
Database errors are translated into StorageError so callers handle failures
consistently.
"""

import sqlite3
from collections import defaultdict

from .models import EXPENSE, INCOME, Transaction

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    kind         TEXT    NOT NULL CHECK (kind IN ('income', 'expense')),
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    date         TEXT    NOT NULL CHECK (date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    category     TEXT    NOT NULL COLLATE NOCASE CHECK (length(trim(category)) > 0),
    description  TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions (date);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions (category);
"""


class StorageError(Exception):
    """Raised when the database cannot be opened or queried."""


def _to_transaction(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        kind=row["kind"],
        amount_cents=row["amount_cents"],
        date=row["date"],
        category=row["category"],
        description=row["description"],
    )


class TransactionStore:
    def __init__(self, path: str):
        try:
            self._conn = sqlite3.connect(path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA busy_timeout = 5000")
            self._conn.executescript(SCHEMA)
        except sqlite3.Error as exc:
            raise StorageError(f"Could not open database '{path}': {exc}") from exc

    def __enter__(self) -> "TransactionStore":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def add(self, tx: Transaction) -> int:
        try:
            with self._conn:
                cur = self._conn.execute(
                    "INSERT INTO transactions "
                    "(kind, amount_cents, date, category, description) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (tx.kind, tx.amount_cents, tx.date, tx.category, tx.description),
                )
        except sqlite3.Error as exc:
            raise StorageError(f"Could not save transaction: {exc}") from exc
        return int(cur.lastrowid)

    def get(self, tx_id: int) -> Transaction | None:
        try:
            row = self._conn.execute(
                "SELECT * FROM transactions WHERE id = ?", (tx_id,)
            ).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not read transaction #{tx_id}: {exc}") from exc
        return _to_transaction(row) if row else None

    def count(self) -> int:
        try:
            row = self._conn.execute(
                "SELECT COUNT(*) AS total FROM transactions"
            ).fetchone()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not count transactions: {exc}") from exc
        return int(row["total"])

    def list_transactions(self, category: str | None = None) -> list[Transaction]:
        query = "SELECT * FROM transactions"
        params: tuple = ()
        if category is not None:
            query += " WHERE category = ?"  # COLLATE NOCASE handles case-insensitive match
            params = (category,)
        query += " ORDER BY date, id"
        try:
            rows = self._conn.execute(query, params).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not list transactions: {exc}") from exc
        return [_to_transaction(r) for r in rows]

    def update(self, tx: Transaction) -> bool:
        """Update the stored row matching tx.id. Returns False if not found."""
        try:
            with self._conn:
                cur = self._conn.execute(
                    "UPDATE transactions SET kind = ?, amount_cents = ?, date = ?, "
                    "category = ?, description = ? WHERE id = ?",
                    (
                        tx.kind,
                        tx.amount_cents,
                        tx.date,
                        tx.category,
                        tx.description,
                        tx.id,
                    ),
                )
        except sqlite3.Error as exc:
            raise StorageError(f"Could not update transaction: {exc}") from exc
        return cur.rowcount > 0

    def delete(self, tx_id: int) -> bool:
        try:
            with self._conn:
                cur = self._conn.execute(
                    "DELETE FROM transactions WHERE id = ?", (tx_id,)
                )
        except sqlite3.Error as exc:
            raise StorageError(f"Could not delete transaction: {exc}") from exc
        return cur.rowcount > 0

    def categories(self) -> list[str]:
        """Return distinct categories sorted alphabetically (canonical casing)."""
        try:
            rows = self._conn.execute(
                "SELECT MIN(category COLLATE BINARY) AS name FROM transactions "
                "GROUP BY category ORDER BY name COLLATE NOCASE"
            ).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not load categories: {exc}") from exc
        return [r["name"] for r in rows]

    def totals(self) -> dict[str, int]:
        """Return overall totals in cents: {'income': ..., 'expense': ...}."""
        result = {INCOME: 0, EXPENSE: 0}
        try:
            rows = self._conn.execute(
                "SELECT kind, SUM(amount_cents) AS total "
                "FROM transactions GROUP BY kind"
            ).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not compute totals: {exc}") from exc
        for row in rows:
            result[row["kind"]] = row["total"]
        return result

    def monthly_totals(self) -> dict[str, dict[str, int]]:
        """Return {'YYYY-MM': {'income': cents, 'expense': cents}} in chronological order."""
        try:
            rows = self._conn.execute(
                "SELECT substr(date, 1, 7) AS month, kind, SUM(amount_cents) AS total "
                "FROM transactions GROUP BY month, kind ORDER BY month"
            ).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not compute monthly summary: {exc}") from exc
        months: dict[str, dict[str, int]] = defaultdict(
            lambda: {INCOME: 0, EXPENSE: 0}
        )
        for row in rows:
            months[row["month"]][row["kind"]] = row["total"]
        return dict(months)

    def expenses_by_category(self, month: str) -> list[tuple[str, int]]:
        """Return expense totals per category for one month, largest first."""
        try:
            rows = self._conn.execute(
                "SELECT MIN(category COLLATE BINARY) AS name, SUM(amount_cents) AS total "
                "FROM transactions WHERE kind = ? AND substr(date, 1, 7) = ? "
                "GROUP BY category ORDER BY total DESC, name COLLATE NOCASE",
                (EXPENSE, month),
            ).fetchall()
        except sqlite3.Error as exc:
            raise StorageError(f"Could not compute category breakdown: {exc}") from exc
        return [(r["name"], r["total"]) for r in rows]
