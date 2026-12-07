# Pre-Implementation Research & Design Document

**Project:** Personal Expense Management System  
**Assignment:** Lotus Intelligent Systems — Engineering Internship (Assignment 001)

---

## 1. What problem are you trying to solve?

Many individuals track spending informally (through bank alerts, mental estimates, or scattered notes), which makes it difficult to answer basic financial questions:

- How much total income and how many total expenses have been recorded?
- What is the current available balance?
- Which categories consume the largest share of spending in a given month?
- How does net cash flow change from month to month?

The goal is to build a reliable, lightweight personal finance tool that lets an individual record, update, filter, and summarize income and expenses locally without relying on external services or complex spreadsheets.

---

## 2. How do you intend to solve it?

I will build a modular command-line application (CLI) organized into clear layers so each responsibility is isolated and independently testable:

1. **Data Model (`models.py`):** A single `Transaction` dataclass representing an income or expense record.
2. **Validation Layer (`validation.py`):** Pure functions that validate and normalize raw user strings (type, amount, date, category, description, ID, month) before any data touches storage.
3. **Persistence Layer (`storage.py`):** A `TransactionStore` class encapsulating all SQLite queries, schema constraints, and error handling.
4. **Presentation Layer (`ui.py`, `formatting.py`):** Pure formatting functions that turn domain data into aligned Unicode box-drawing tables and summary views, with optional ANSI color support that automatically disables itself when output is piped or `NO_COLOR` is set.
5. **Interactive CLI (`cli.py`):** A menu-driven loop connecting user prompts to the validation, storage, and formatting layers, with support for cancelling mid-entry (`cancel`) and keeping existing values during edits.

---

## 3. How will you structure and store the data?

Data will be stored in a local **SQLite** database (`expenses.db` by default) in a single `transactions` table:

| Column | Type | Constraints | Notes |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Unique transaction identifier |
| `kind` | `TEXT` | `NOT NULL CHECK (kind IN ('income', 'expense'))` | Enforces valid transaction type at DB level |
| `amount_cents` | `INTEGER` | `NOT NULL CHECK (amount_cents > 0)` | Stored in integer cents to prevent float rounding errors |
| `date` | `TEXT` | `NOT NULL CHECK (date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')` | ISO 8601 (`YYYY-MM-DD`) so lexicographical sorting matches chronological order |
| `category` | `TEXT` | `NOT NULL COLLATE NOCASE CHECK (length(trim(category)) > 0)` | Case-insensitive grouping/filtering |
| `description` | `TEXT` | `NOT NULL DEFAULT ''` | Optional free-text note |

Indexes are added on `date` and `category` to keep chronological listings, category filters, and monthly aggregations fast as the dataset grows.

---

## 4. What technologies have you selected and why?

- **Python 3 (Standard Library only):** Python is readable, fast to iterate on, and ships with everything needed (`sqlite3`, `decimal`, `datetime`, `argparse`, `dataclasses`, `unittest`). Avoiding third-party frameworks keeps setup zero-friction and directly aligns with the requirement not to introduce complex frameworks without strong justification.
- **SQLite (`sqlite3`) over JSON/CSV:**
  - **Atomic writes:** SQLite transactions protect data integrity if the program exits unexpectedly, whereas rewriting a flat JSON/CSV file risks corruption on interruption.
  - **Built-in querying:** Filtering by category, chronological sorting, and monthly `GROUP BY` aggregations are concise, accurate, and fast in SQL.
  - **Schema enforcement:** `CHECK` constraints provide a second layer of defense beyond application-level validation.
- **Integer Cents + `decimal.Decimal` Parsing:** Binary floating-point numbers cannot represent values like `0.10` exactly (e.g., `0.1 + 0.2 == 0.30000000000000004`). Parsing user input via `Decimal` and storing integer cents guarantees exact arithmetic.
- **Git:** Version control to track incremental changes, isolate bug fixes, and maintain a clean commit history.

---

## 5. What potential problems or edge cases do you anticipate?

1. **Floating-point precision errors:** Handled by parsing with `Decimal` and storing amounts as integer cents.
2. **Malformed numeric inputs:** Inputs such as `1,50` (misplaced comma), `1e2`, `nan`, `inf`, negative numbers, zero, or more than two decimal places must be rejected rather than silently coerced.
3. **Invalid calendar dates:** Dates like `2026-02-30` or `2025-02-29` (non-leap year) must be caught using `datetime.date.fromisoformat`.
4. **Case inconsistency in categories:** Users may type `food`, `Food`, and `FOOD`. SQLite `COLLATE NOCASE` groups them together, while `MIN(category COLLATE BINARY)` ensures a consistent display label.
5. **Unicode digits and non-numeric IDs:** In Python, `"²".isdigit()` returns `True` even though `int("²")` raises `ValueError`. Checking `isascii() and isdigit()` prevents unhandled crashes.
6. **Table misalignment with ANSI colors or long text:** ANSI escape sequences add invisible characters to string length. Calculating padding with ANSI-stripped lengths and clipping long categories/descriptions keeps table borders aligned.
7. **Database access errors:** Unwritable paths, locked files, or closed connections must be caught and reported cleanly as `StorageError` rather than dumping raw stack traces.
8. **Empty state and abrupt exits:** Viewing, editing, deleting, or filtering on an empty database should show clear messages; `Ctrl+C` (`KeyboardInterrupt`) and `EOF` should exit cleanly and close the database connection.
