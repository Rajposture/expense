# Approach, Bug Fixes, Limitations, and Learnings

**Project:** Personal Expense Management System  
**Assignment:** Lotus Intelligent Systems — Engineering Internship (Assignment 001)

---

## 1. Implementation Approach

The application was structured around strict separation of concerns so that business logic, storage, validation, and terminal presentation remain independent:

- **`models.py`** defines the `Transaction` dataclass and type constants (`income`, `expense`).
- **`validation.py`** contains pure parsing functions. Every user input passes through a dedicated parser (`parse_kind`, `parse_amount`, `parse_date`, `parse_month`, `parse_category`, `parse_description`, `parse_id`) before reaching the database.
- **`storage.py`** owns all SQLite operations. Every query uses parameterized placeholders (`?`) to prevent SQL injection, and every database operation translates `sqlite3.Error` into `StorageError`.
- **`ui.py` and `formatting.py`** separate low-level terminal rendering (color detection, ANSI-safe width calculation, box-drawing tables) from domain-specific layouts (transaction tables, totals summary, monthly report, category share bars).
- **`cli.py`** coordinates the interactive loop, supports cancelling any prompt via `cancel`, shows live record count and balance in the menu header, and closes the SQLite connection cleanly in a `finally` block.

---

## 2. Key Bugs Identified and Fixed During Development

During testing and code review, several subtle issues were caught and resolved:

1. **Silent misparsing of malformed commas in amounts (`validation.py`):**  
   Simply stripping commas (`text.replace(",", "")`) previously allowed `"1,50"` to be silently interpreted as `150.00` (a 100x error) and accepted scientific notation (`1e2`) or underscore literals (`1_000`). Replaced with a strict regex allowing only valid thousands grouping or plain decimals up to two decimal places.
2. **Unicode digit crash in ID parsing (`validation.py`):**  
   Python's `str.isdigit()` returns `True` for superscripts like `"²"`, which then crashed `int()`. Added an `isascii()` guard.
3. **Inconsistent year validation between dates and months (`validation.py`):**  
   `parse_date` enforced `year >= 1900`, whereas `parse_month` accepted `"0000-01"` and `"1800-05"`. Aligned both to enforce `MIN_YEAR = 1900`.
4. **Unhandled SQLite errors on read queries (`storage.py`):**  
   Write methods (`add`, `update`, `delete`) wrapped `sqlite3.Error` in `StorageError`, but read methods (`get`, `list_transactions`, `totals`, `monthly_totals`, `expenses_by_category`) did not. Added consistent error wrapping across all methods, plus `PRAGMA busy_timeout` and stricter schema `CHECK` constraints.
5. **Non-deterministic category casing (`storage.py`):**  
   Using `MIN(category)` on a `COLLATE NOCASE` column could return lowercase `"food"` instead of `"Food"` depending on insertion order. Switched to `MIN(category COLLATE BINARY)` for deterministic canonical casing.
6. **Negative handling in `cents_to_input` and short-width clipping (`formatting.py`):**  
   `divmod(-50, 100)` produced `(-1, 50)` (`-1.50` instead of `-0.50`), and `_clip(text, width)` sliced negatively when `width <= 3`. Both edge cases were fixed and covered by unit tests.
7. **Empty-database UX in Edit/Delete/Filter (`cli.py`):**  
   Previously, selecting Edit, Delete, or Filter on an empty database still prompted for an ID or category before failing. Now those flows short-circuit immediately with a clear message, and Edit displays the selected record before prompting for changes.

---

## 3. Current Limitations

- **Single currency:** Amounts are stored as numeric cents without a currency code per transaction (all records assume one personal currency).
- **Single user / local file:** SQLite is ideal for a single local user, not concurrent multi-user network access.
- **No recurring transactions or budgets:** Recurring bills, budget alerts, and CSV/PDF export are outside the current scope but can be layered onto `TransactionStore` cleanly.
- **Exact category matching:** Filtering matches the full category name (case-insensitively) rather than partial substring search.

---

## 4. Key Learnings

- **Representing money as integers pays off immediately:** Eliminating floating-point rounding bugs at the data model layer simplifies every aggregation and test.
- **Keeping I/O out of formatting and validation makes testing fast:** Because `validation.py`, `formatting.py`, and `storage.py` (with `:memory:` SQLite) require no terminal interaction, the entire 41-test suite runs in under 0.1 seconds.
- **Terminal UI polish does not require heavy dependencies:** A small, well-tested helper (`ui.py`) with ANSI-safe width calculation and `NO_COLOR` support provides clean box-drawing tables without introducing external packages or breaking piped output.
- **Database constraints complement application validation:** Enforcing `CHECK` constraints in SQLite ensures data integrity even if rows are inserted by another script or future code path.
