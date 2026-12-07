# 15-Minute Demonstration Guide

Use this walkthrough to structure the live 15-minute presentation and explain the code clearly during Q&A.

---

## 1. Problem & Architecture Overview (0:00 – 3:00)

- Briefly state the problem: helping an individual record, manage, and analyze personal income and expenses locally.
- Walk through the module layout (`models.py`, `validation.py`, `storage.py`, `ui.py`, `formatting.py`, `cli.py`).
- Highlight two core engineering choices:
  1. **Zero external dependencies** (pure Python stdlib + SQLite) to keep the tool simple, portable, and easy to reason about.
  2. **Integer cents + `Decimal` parsing** so totals never suffer from floating-point rounding errors.

## 2. Live CLI Walkthrough (3:00 – 9:00)

Launch with a clean demo database:

```bash
python main.py --db demo.db
```

1. **Add transactions (Option 1):**
   - Add an income entry (`Salary`, `50000`, `2026-01-01`).
   - Add two expenses (`Rent`, `15000`, `2026-01-03`; `Food`, `3250.50`, `2026-01-10`).
   - Intentionally trigger validation once (e.g., enter `-100` or `1,50` for amount) to demonstrate reprompting without crashing.
   - Show `cancel` mid-entry to demonstrate safe abort.
2. **View all transactions (Option 2):** Show chronological ordering, aligned box-drawing table, and summary footer.
3. **Edit a transaction (Option 3):** Update an amount while pressing Enter on other fields to keep existing values.
4. **Filter by category (Option 6):** Filter using lowercase `food` to demonstrate case-insensitive matching.
5. **Totals & Balance (Option 5):** Show total income, total expenses, and available balance.
6. **Monthly Summary (Option 7):** Show the monthly table and drill into `2026-01` for the category breakdown with distribution bars.
7. **Persistence check:** Exit (`0`), restart `python main.py --db demo.db`, and show that all records and balances remain intact.
8. **Delete a transaction (Option 4):** Decline once (`n`), then confirm (`y`).

## 3. Code & Testing Walkthrough (9:00 – 13:00)

- Run the automated test suite live:
  ```bash
  python -m unittest discover -s tests -v
  ```
- Open `storage.py` to show parameterized SQL queries, `CHECK` constraints, and `StorageError` handling.
- Open `validation.py` to show how malformed commas, leap years, and invalid IDs are caught.
- Open `ui.py` to explain ANSI-safe width calculation (`visible_len`) and `NO_COLOR` / non-TTY fallback.

## 4. Limitations & Q&A (13:00 – 15:00)

- Mention known limitations honestly (single currency, local single-user SQLite, exact category filter) and how the modular design makes future additions (CSV export, budgets, recurring entries) straightforward.
