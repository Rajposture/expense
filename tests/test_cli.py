"""End-to-end tests that drive the interactive CLI with scripted input."""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from expense_tracker.cli import main
from expense_tracker.storage import TransactionStore


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.folder.name, "test.db")

    def tearDown(self):
        self.folder.cleanup()

    def session(self, *lines):
        out = io.StringIO()
        with patch("builtins.input", side_effect=list(lines)), redirect_stdout(out):
            code = main(["--db", self.db, "--no-color"])
        self.assertEqual(code, 0)
        return out.getvalue()

    def rows(self):
        with TransactionStore(self.db) as store:
            return store.list_transactions()

    def test_add_then_view_and_totals(self):
        output = self.session(
            "1", "2", "250.75", "2026-01-10", "Food", "groceries",
            "1", "1", "1000", "2026-01-01", "Salary", "",
            "2", "5", "0",
        )
        self.assertIn("Saved transaction #1", output)
        self.assertIn("groceries", output)
        self.assertIn("Available balance", output)
        self.assertIn("749.25", output)
        self.assertEqual(len(self.rows()), 2)

    def test_invalid_input_is_reprompted(self):
        output = self.session(
            "1", "2", "abc", "-4", "1,50", "10", "2026-13-40", "2026-01-10", "", "Food", "",
            "0",
        )
        self.assertEqual(output.count("Invalid input"), 5)
        self.assertEqual(len(self.rows()), 1)

    def test_cancel_discards_entry(self):
        output = self.session("1", "2", "10", "cancel", "0")
        self.assertIn("Cancelled.", output)
        self.assertEqual(self.rows(), [])

    def test_edit_keeps_blank_fields(self):
        self.session("1", "2", "10", "2026-01-10", "Food", "lunch", "0")
        self.session("3", "1", "", "55.5", "", "", "", "0")
        row = self.rows()[0]
        self.assertEqual(row.amount_cents, 5550)
        self.assertEqual(row.category, "Food")
        self.assertEqual(row.description, "lunch")

    def test_edit_and_delete_when_empty(self):
        output = self.session("3", "4", "6", "0")
        self.assertEqual(output.count("No transactions recorded yet."), 3)

    def test_delete_requires_confirmation(self):
        self.session("1", "2", "10", "2026-01-10", "Food", "", "0")
        self.session("4", "1", "n", "0")
        self.assertEqual(len(self.rows()), 1)
        self.session("4", "1", "y", "0")
        self.assertEqual(self.rows(), [])

    def test_unknown_id_and_menu_choice(self):
        self.session("1", "2", "10", "2026-01-10", "Food", "", "0")
        output = self.session("9", "4", "42", "0")
        self.assertIn("Please choose a number", output)
        self.assertIn("No transaction with ID 42", output)

    def test_monthly_summary_and_filter(self):
        self.session(
            "1", "2", "100", "2026-01-10", "Food", "",
            "1", "2", "300", "2026-01-12", "Rent", "",
            "0",
        )
        output = self.session("7", "2026-01", "6", "food", "0")
        self.assertIn("2026-01", output)
        self.assertIn("Rent", output)
        self.assertIn("75.0%", output)
        self.assertIn("100.00", output)

    def test_eof_exits_cleanly(self):
        out = io.StringIO()
        with patch("builtins.input", side_effect=EOFError), redirect_stdout(out):
            self.assertEqual(main(["--db", self.db, "--no-color"]), 0)

    def test_unopenable_database_returns_error_code(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--db", "/nonexistent-folder/x.db"]), 1)


if __name__ == "__main__":
    unittest.main()
