"""Input parsing and validation for user-supplied values.

Each parser accepts raw text and returns a normalized value or raises
ValidationError with a message suitable for direct display.
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from .models import EXPENSE, INCOME

MAX_AMOUNT = Decimal("1000000000")  # 1,000,000,000.00
MIN_YEAR = 1900
MAX_CATEGORY_LENGTH = 50
MAX_DESCRIPTION_LENGTH = 200

# Accepts either plain numbers (1250, 1250.5, 0.99) or properly grouped
# thousands (1,250.50, 12,345,678). Rejects malformed commas like '1,50'
# and scientific notation like '1e2'.
_AMOUNT_RE = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class ValidationError(ValueError):
    """Raised when user input fails validation."""


def parse_kind(text: str) -> str:
    value = text.strip().lower()
    if value in ("1", "i", "income"):
        return INCOME
    if value in ("2", "e", "expense"):
        return EXPENSE
    raise ValidationError("Enter 'income' or 'expense' (or 1 / 2).")


def parse_amount(text: str) -> int:
    """Parse a positive monetary string (e.g. '1,250.50') into integer cents."""
    raw = text.strip()
    if not raw:
        raise ValidationError("Amount is required.")
    if raw.startswith("-"):
        raise ValidationError("Amount must be greater than zero.")
    if not _AMOUNT_RE.match(raw):
        raise ValidationError(
            f"'{raw}' is not a valid amount. Use up to two decimal places (e.g. 1250.50)."
        )

    cleaned = raw.replace(",", "")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation:
        raise ValidationError(f"'{raw}' is not a valid number.") from None

    if not amount.is_finite():
        raise ValidationError("Amount must be a finite number.")
    if amount <= 0:
        raise ValidationError("Amount must be greater than zero.")
    if amount > MAX_AMOUNT:
        raise ValidationError(f"Amount cannot exceed {MAX_AMOUNT:,.2f}.")

    return int((amount * 100).to_integral_exact())


def parse_date(text: str) -> str:
    """Validate a calendar date in YYYY-MM-DD format."""
    value = text.strip()
    if not _DATE_RE.match(value):
        raise ValidationError("Date must be in YYYY-MM-DD format.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValidationError(f"'{value}' is not a real calendar date.") from None
    if parsed.year < MIN_YEAR:
        raise ValidationError(f"Year must be {MIN_YEAR} or later.")
    return value


def parse_month(text: str) -> str:
    """Validate a month string in YYYY-MM format."""
    value = text.strip()
    match = _MONTH_RE.match(value)
    if not match:
        raise ValidationError("Month must be in YYYY-MM format (e.g. 2026-03).")
    year = int(match.group(1))
    if year < MIN_YEAR:
        raise ValidationError(f"Year must be {MIN_YEAR} or later.")
    return value


def parse_category(text: str) -> str:
    value = " ".join(text.split())
    if not value:
        raise ValidationError("Category is required.")
    if len(value) > MAX_CATEGORY_LENGTH:
        raise ValidationError(
            f"Category must be at most {MAX_CATEGORY_LENGTH} characters."
        )
    return value


def parse_description(text: str) -> str:
    value = " ".join(text.split())
    if len(value) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(
            f"Description must be at most {MAX_DESCRIPTION_LENGTH} characters."
        )
    return value


def parse_id(text: str) -> int:
    value = text.strip()
    if not (value.isascii() and value.isdigit()) or int(value) == 0:
        raise ValidationError("ID must be a positive whole number.")
    return int(value)
