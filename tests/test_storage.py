import os
import tempfile
import unittest

from expense_tracker.models import Transaction
from expense_tracker.storage import StorageError, TransactionStore


def tx(kind, cents, day, category, desc=""):
    return Transaction(kind, cents, day, category, desc)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = TransactionStore(":memory:")

    def tearDown(self):
        self.store.close()

    def test_add_and_get(self):
        new_id = self.store.add(tx("expense", 1250, "2026-01-05", "Food", "lunch"))
        saved = self.store.get(new_id)
        self.assertEqual(saved.amount_cents, 1250)
        self.assertEqual(saved.category, "Food")
        self.assertEqual(self.store.count(), 1)
        self.assertIsNone(self.store.get(999))

    def test_list_is_ordered_by_date(self):
        self.store.add(tx("expense", 100, "2026-03-01", "A"))
        self.store.add(tx("expense", 100, "2026-01-01", "B"))
        dates = [t.date for t in self.store.list_transactions()]
        self.assertEqual(dates, ["2026-01-01", "2026-03-01"])

    def test_category_filter_ignores_case(self):
        self.store.add(tx("expense", 100, "2026-01-01", "Food"))
        self.store.add(tx("expense", 200, "2026-01-02", "Travel"))
        self.assertEqual(len(self.store.list_transactions("food")), 1)
        self.assertEqual(len(self.store.list_transactions("FOOD")), 1)
        self.assertEqual(self.store.list_transactions("Rent"), [])

    def test_categories_canonical_casing(self):
        self.store.add(tx("expense", 100, "2026-01-01", "food"))
        self.store.add(tx("expense", 200, "2026-01-02", "Food"))
        self.assertEqual(self.store.categories(), ["Food"])

    def test_update(self):
        new_id = self.store.add(tx("expense", 100, "2026-01-01", "Food"))
        changed = tx("income", 900, "2026-02-02", "Salary", "bonus")
        changed.id = new_id
        self.assertTrue(self.store.update(changed))
        saved = self.store.get(new_id)
        self.assertEqual(
            (saved.kind, saved.amount_cents, saved.category),
            ("income", 900, "Salary"),
        )
        changed.id = 12345
        self.assertFalse(self.store.update(changed))

    def test_delete(self):
        new_id = self.store.add(tx("expense", 100, "2026-01-01", "Food"))
        self.assertTrue(self.store.delete(new_id))
        self.assertFalse(self.store.delete(new_id))
        self.assertEqual(self.store.list_transactions(), [])

    def test_totals_are_exact(self):
        # Ten payments of 0.10 must sum to exactly 1.00 (floats would not).
        for _ in range(10):
            self.store.add(tx("expense", 10, "2026-01-01", "Misc"))
        self.store.add(tx("income", 5000, "2026-01-01", "Salary"))
        totals = self.store.totals()
        self.assertEqual(totals["expense"], 100)
        self.assertEqual(totals["income"], 5000)

    def test_totals_when_empty(self):
        self.assertEqual(self.store.totals(), {"income": 0, "expense": 0})

    def test_monthly_totals(self):
        self.store.add(tx("income", 10000, "2026-01-31", "Salary"))
        self.store.add(tx("expense", 2500, "2026-01-15", "Food"))
        self.store.add(tx("expense", 700, "2026-02-01", "Food"))
        months = self.store.monthly_totals()
        self.assertEqual(months["2026-01"], {"income": 10000, "expense": 2500})
        self.assertEqual(months["2026-02"], {"income": 0, "expense": 700})
        self.assertEqual(list(months), ["2026-01", "2026-02"])

    def test_expenses_by_category(self):
        self.store.add(tx("expense", 300, "2026-01-02", "food"))
        self.store.add(tx("expense", 200, "2026-01-09", "Food"))
        self.store.add(tx("expense", 900, "2026-01-10", "Rent"))
        self.store.add(tx("expense", 500, "2026-02-10", "Rent"))
        self.store.add(tx("income", 700, "2026-01-11", "Gift"))
        rows = self.store.expenses_by_category("2026-01")
        self.assertEqual(rows, [("Rent", 900), ("Food", 500)])

    def test_rejects_invalid_rows_at_database_level(self):
        with self.assertRaises(StorageError):
            self.store.add(tx("transfer", 100, "2026-01-01", "X"))
        with self.assertRaises(StorageError):
            self.store.add(tx("expense", 0, "2026-01-01", "X"))
        with self.assertRaises(StorageError):
            self.store.add(tx("expense", 100, "2026-01-01", "   "))
        with self.assertRaises(StorageError):
            self.store.add(tx("expense", 100, "bad-date", "Food"))

    def test_closed_db_read_raises_storage_error(self):
        self.store.close()
        with self.assertRaises(StorageError):
            self.store.list_transactions()
        with self.assertRaises(StorageError):
            self.store.totals()


class PersistenceTests(unittest.TestCase):
    def test_data_survives_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.db")
            with TransactionStore(path) as first:
                first.add(tx("expense", 4200, "2026-04-01", "Food", "dinner"))

            with TransactionStore(path) as second:
                rows = second.list_transactions()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].description, "dinner")

    def test_unopenable_path_raises_storage_error(self):
        with self.assertRaises(StorageError):
            TransactionStore("/nonexistent-folder/sub/data.db")


if __name__ == "__main__":
    unittest.main()
