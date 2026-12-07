import { formatCents } from "../format";
import type { CurrencySymbol, TotalsSummary } from "../types";

interface SummaryStripProps {
  totals: TotalsSummary;
  currency: CurrencySymbol;
}

export function SummaryStrip({ totals, currency }: SummaryStripProps) {
  const balanceClass =
    totals.balance > 0
      ? "text-income"
      : totals.balance < 0
      ? "text-expense"
      : "";

  const savingsRate =
    totals.income > 0
      ? Math.round(((totals.income - totals.expense) / totals.income) * 100)
      : null;

  return (
    <section className="summary-strip" aria-label="Account totals">
      <div className="summary-cell">
        <span className="summary-label">Available Balance</span>
        <span className={`summary-value ${balanceClass}`}>
          {formatCents(totals.balance, { currency })}
        </span>
        <span className="summary-meta">
          {totals.count} {totals.count === 1 ? "entry" : "entries"} recorded
          {savingsRate !== null ? ` · ${savingsRate}% net margin` : ""}
        </span>
      </div>

      <div className="summary-cell">
        <span className="summary-label">Total Income</span>
        <span className="summary-value text-income">
          {formatCents(totals.income, { currency })}
        </span>
        <span className="summary-meta">All recorded inflows</span>
      </div>

      <div className="summary-cell">
        <span className="summary-label">Total Expenses</span>
        <span className="summary-value text-expense">
          {formatCents(totals.expense, { currency })}
        </span>
        <span className="summary-meta">All recorded outflows</span>
      </div>
    </section>
  );
}
