import unittest

from expense_tracker import formatting as fmt
from expense_tracker import ui
from expense_tracker.models import Transaction


class FormatTests(unittest.TestCase):
    def test_format_cents(self):
        self.assertEqual(fmt.format_cents(0), "0.00")
        self.assertEqual(fmt.format_cents(5), "0.05")
        self.assertEqual(fmt.format_cents(123456789), "1,234,567.89")
        self.assertEqual(fmt.format_cents(-50), "-0.50")

    def test_cents_to_input_round_trips_and_handles_negative(self):
        from expense_tracker.validation import parse_amount

        for cents in (1, 99, 100, 123456):
            self.assertEqual(parse_amount(fmt.cents_to_input(cents)), cents)
        self.assertEqual(fmt.cents_to_input(-50), "-0.50")

    def test_empty_renders(self):
        self.assertEqual(fmt.render_transactions([]), "No transactions found.")
        self.assertEqual(fmt.render_monthly({}), "No transactions found.")

    def test_long_text_is_clipped_and_aligned(self):
        t = Transaction("expense", 100, "2026-01-01", "C" * 30, "d" * 80, id=1)
        rendered = fmt.render_transactions([t], color=False)
        lines = rendered.splitlines()
        self.assertIn("...", rendered)
        # Every border and row in a box table must have identical visible width.
        widths = {ui.visible_len(line) for line in lines}
        self.assertEqual(len(widths), 1)

    def test_color_output_preserves_alignment(self):
        t = Transaction("income", 250000, "2026-01-01", "Salary", "Jan pay", id=1)
        rendered = fmt.render_transactions([t], color=True)
        lines = rendered.splitlines()
        widths = {ui.visible_len(line) for line in lines}
        self.assertEqual(len(widths), 1)
        self.assertIn("\x1b[", rendered)

    def test_balance_can_be_negative(self):
        text = fmt.render_totals({"income": 1000, "expense": 2500})
        self.assertIn("-15.00", text)

    def test_clip_tiny_width(self):
        self.assertEqual(fmt._clip("abcdef", 3), "abc")
        self.assertEqual(fmt._clip("abcdef", 2), "ab")


if __name__ == "__main__":
    unittest.main()
