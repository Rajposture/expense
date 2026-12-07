export type TransactionKind = "income" | "expense";

export interface Transaction {
  id: number;
  kind: TransactionKind;
  amount_cents: number;
  date: string; // YYYY-MM-DD
  category: string;
  description: string;
}

export interface TotalsSummary {
  income: number;
  expense: number;
  balance: number;
  count: number;
}

export interface MonthlyRow {
  month: string; // YYYY-MM
  income: number;
  expense: number;
  net: number;
}

export interface CategoryBreakdownRow {
  category: string;
  amount_cents: number;
  share_pct: number;
}

export interface TransactionsResponse {
  transactions: Transaction[];
  filtered_totals: TotalsSummary;
}

export interface SummaryResponse {
  totals: TotalsSummary;
  categories: string[];
  monthly: MonthlyRow[];
  selected_month: string | null;
  category_breakdown: CategoryBreakdownRow[];
}

export interface HealthResponse {
  ok: boolean;
  database: string;
  count: number;
}

export interface TransactionPayload {
  kind: TransactionKind;
  amount: string;
  date: string;
  category: string;
  description: string;
}

export interface TransactionFilters {
  q: string;
  category: string;
  kind: "all" | TransactionKind;
  month: string;
  sort: "desc" | "asc";
}

export type CurrencySymbol = "" | "₹" | "$" | "€" | "£";
