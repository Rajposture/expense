import unittest

from expense_tracker import validation as val


class AmountTests(unittest.TestCase):
    def test_valid_amounts_become_cents(self):
        self.assertEqual(val.parse_amount("12.50"), 1250)
        self.assertEqual(val.parse_amount("1,000"), 100000)
        self.assertEqual(val.parse_amount("1,234,567.89"), 123456789)
        self.assertEqual(val.parse_amount("0.10"), 10)
        self.assertEqual(val.parse_amount(" 5 "), 500)
        self.assertEqual(val.parse_amount("25.5"), 2550)

    def test_rejects_bad_amounts(self):
        bad_inputs = [
            "",
            "abc",
            "0",
            "0.00",
            "-5",
            "1.234",
            "nan",
            "inf",
            "1e12",
            "1e2",
            "1.2.3",
            "1,50",       # malformed comma (must not silently become 150)
            "1,23,45",    # malformed comma grouping
            ",,50",
            "1_000",      # underscore numeric literal
            "+50",
            "1000000001", # exceeds max
        ]
        for text in bad_inputs:
            with self.subTest(text=text):
                with self.assertRaises(val.ValidationError):
                    val.parse_amount(text)


class DateTests(unittest.TestCase):
    def test_valid_date(self):
        self.assertEqual(val.parse_date("2026-02-28"), "2026-02-28")

    def test_rejects_bad_dates(self):
        bad_dates = [
            "",
            "2026-2-8",
            "28-02-2026",
            "2026-02-30",
            "2025-13-01",
            "1800-01-01",
            "20260101",
        ]
        for text in bad_dates:
            with self.subTest(text=text):
                with self.assertRaises(val.ValidationError):
                    val.parse_date(text)

    def test_leap_day(self):
        self.assertEqual(val.parse_date("2024-02-29"), "2024-02-29")
        with self.assertRaises(val.ValidationError):
            val.parse_date("2025-02-29")


class OtherFieldTests(unittest.TestCase):
    def test_kind(self):
        self.assertEqual(val.parse_kind("1"), "income")
        self.assertEqual(val.parse_kind("i"), "income")
        self.assertEqual(val.parse_kind("2"), "expense")
        self.assertEqual(val.parse_kind("Expense"), "expense")
        with self.assertRaises(val.ValidationError):
            val.parse_kind("gift")

    def test_category_whitespace_is_collapsed(self):
        self.assertEqual(val.parse_category("  Eating   Out "), "Eating Out")
        with self.assertRaises(val.ValidationError):
            val.parse_category("   ")
        with self.assertRaises(val.ValidationError):
            val.parse_category("x" * 51)

    def test_description_limit(self):
        self.assertEqual(val.parse_description(""), "")
        self.assertEqual(val.parse_description("  a   b  "), "a b")
        with self.assertRaises(val.ValidationError):
            val.parse_description("x" * 201)

    def test_month(self):
        self.assertEqual(val.parse_month("2026-03"), "2026-03")
        for text in ["2026-13", "2026-3", "March", "", "1800-05", "0000-01"]:
            with self.subTest(text=text):
                with self.assertRaises(val.ValidationError):
                    val.parse_month(text)

    def test_id(self):
        self.assertEqual(val.parse_id("7"), 7)
        for text in ["0", "-1", "x", "", "1.5", "²", "١"]:
            with self.subTest(text=text):
                with self.assertRaises(val.ValidationError):
                    val.parse_id(text)


if __name__ == "__main__":
    unittest.main()
