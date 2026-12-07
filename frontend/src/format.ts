import type { CurrencySymbol, TransactionKind, TransactionPayload } from "./types";

const AMOUNT_RE = /^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const MAX_AMOUNT_CENTS = 100_000_000_000; // 1,000,000,000.00
const MIN_YEAR = 1900;
export const MAX_CATEGORY_LENGTH = 50;
export const MAX_DESCRIPTION_LENGTH = 200;

export function formatCents(
  cents: number,
  options?: { signed?: boolean; currency?: CurrencySymbol }
): string {
  const signed = options?.signed ?? false;
  const currency = options?.currency ?? "";
  const abs = Math.abs(cents);
  const whole = Math.floor(abs / 100);
  const fraction = abs % 100;
  const numberPart = `${whole.toLocaleString("en-US")}.${String(fraction).padStart(2, "0")}`;
  const prefix = currency ? `${currency}` : "";

  if (cents < 0) {
    return `-${prefix}${numberPart}`;
  }
  if (signed && cents > 0) {
    return `+${prefix}${numberPart}`;
  }
  return `${prefix}${numberPart}`;
}

export function centsToInput(cents: number): string {
  const abs = Math.abs(cents);
  const whole = Math.floor(abs / 100);
  const fraction = abs % 100;
  return `${whole}.${String(fraction).padStart(2, "0")}`;
}

export function todayISO(): string {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function formatMonthHeading(ym: string): string {
  const [yearStr, monthStr] = ym.split("-");
  const year = Number(yearStr);
  const month = Number(monthStr);
  if (!year || !month) return ym;
  const dt = new Date(Date.UTC(year, month - 1, 1));
  return dt.toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function validateTransactionForm(
  payload: TransactionPayload
): Partial<Record<keyof TransactionPayload, string>> {
  const errors: Partial<Record<keyof TransactionPayload, string>> = {};

  const kind: TransactionKind = payload.kind;
  if (kind !== "income" && kind !== "expense") {
    errors.kind = "Select income or expense.";
  }

  const rawAmount = payload.amount.trim();
  if (!rawAmount) {
    errors.amount = "Amount is required.";
  } else if (rawAmount.startsWith("-")) {
    errors.amount = "Amount must be greater than zero.";
  } else if (!AMOUNT_RE.test(rawAmount)) {
    errors.amount = "Use up to two decimal places (e.g. 1250.50).";
  } else {
    const cleaned = rawAmount.replace(/,/g, "");
    const [wholePart, fracPart = ""] = cleaned.split(".");
    const cents =
      Number(wholePart) * 100 + Number(fracPart.padEnd(2, "0"));
    if (!Number.isFinite(cents) || cents <= 0) {
      errors.amount = "Amount must be greater than zero.";
    } else if (cents > MAX_AMOUNT_CENTS) {
      errors.amount = "Amount cannot exceed 1,000,000,000.00.";
    }
  }

  const rawDate = payload.date.trim();
  if (!DATE_RE.test(rawDate)) {
    errors.date = "Date must be in YYYY-MM-DD format.";
  } else {
    const [y, m, d] = rawDate.split("-").map(Number);
    const candidate = new Date(Date.UTC(y, m - 1, d));
    const isRealDate =
      candidate.getUTCFullYear() === y &&
      candidate.getUTCMonth() === m - 1 &&
      candidate.getUTCDate() === d;
    if (!isRealDate) {
      errors.date = `'${rawDate}' is not a real calendar date.`;
    } else if (y < MIN_YEAR) {
      errors.date = `Year must be ${MIN_YEAR} or later.`;
    }
  }

  const normalizedCategory = payload.category.trim().replace(/\s+/g, " ");
  if (!normalizedCategory) {
    errors.category = "Category is required.";
  } else if (normalizedCategory.length > MAX_CATEGORY_LENGTH) {
    errors.category = `Category must be at most ${MAX_CATEGORY_LENGTH} characters.`;
  }

  const normalizedDescription = payload.description.trim().replace(/\s+/g, " ");
  if (normalizedDescription.length > MAX_DESCRIPTION_LENGTH) {
    errors.description = `Description must be at most ${MAX_DESCRIPTION_LENGTH} characters.`;
  }

  return errors;
}
