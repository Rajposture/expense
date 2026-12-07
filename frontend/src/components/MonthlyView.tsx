import { formatCents, formatMonthHeading } from "../format";
import type {
  CategoryBreakdownRow,
  CurrencySymbol,
  MonthlyRow,
} from "../types";

interface MonthlyViewProps {
  monthly: MonthlyRow[];
  selectedMonth: string | null;
  breakdown: CategoryBreakdownRow[];
  currency: CurrencySymbol;
  onSelectMonth: (month: string) => void;
  onInspectCategory: (month: string, category: string) => void;
}

export function MonthlyView({
  monthly,
  selectedMonth,
  breakdown,
  currency,
  onSelectMonth,
  onInspectCategory,
}: MonthlyViewProps) {
  if (monthly.length === 0) {
    return (
      <section className="panel">
        <div className="empty-state">
          <p className="empty-title">No monthly data available</p>
          <p className="empty-copy">
            Record at least one transaction to inspect monthly cash flow and
            category expense distribution.
          </p>
        </div>
      </section>
    );
  }

  const totalIncome = monthly.reduce((acc, row) => acc + row.income, 0);
  const totalExpense = monthly.reduce((acc, row) => acc + row.expense, 0);
  const totalNet = totalIncome - totalExpense;
  const breakdownTotal = breakdown.reduce(
    (acc, row) => acc + row.amount_cents,
    0
  );

  return (
    <div className="monthly-grid">
      <section className="panel" aria-label="Monthly cash flow summary">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Monthly Cash Flow</h2>
            <span className="panel-subtitle">
              Select a month row to inspect its expense distribution
            </span>
          </div>
        </div>

        <div className="table-scroll">
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Month</th>
                <th className="col-right">Income</th>
                <th className="col-right">Expenses</th>
                <th className="col-right">Net</th>
              </tr>
            </thead>
            <tbody>
              {monthly.map((row) => {
                const isSelected = row.month === selectedMonth;
                const netClass =
                  row.net > 0
                    ? "text-income"
                    : row.net < 0
                    ? "text-expense"
                    : "";
                return (
                  <tr
                    key={row.month}
                    className={`monthly-row ${isSelected ? "is-selected" : ""}`}
                    onClick={() => onSelectMonth(row.month)}
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectMonth(row.month);
                      }
                    }}
                    aria-selected={isSelected}
                  >
                    <td className="mono">
                      {row.month}{" "}
                      <span className="panel-subtitle">
                        ({formatMonthHeading(row.month)})
                      </span>
                    </td>
                    <td className="col-right mono text-income">
                      {formatCents(row.income, { currency })}
                    </td>
                    <td className="col-right mono text-expense">
                      {formatCents(row.expense, { currency })}
                    </td>
                    <td className={`col-right mono ${netClass}`}>
                      {formatCents(row.net, { currency })}
                    </td>
                  </tr>
                );
              })}
            </tbody>
            <tfoot>
              <tr>
                <td>Total</td>
                <td className="col-right mono text-income">
                  {formatCents(totalIncome, { currency })}
                </td>
                <td className="col-right mono text-expense">
                  {formatCents(totalExpense, { currency })}
                </td>
                <td
                  className={`col-right mono ${
                    totalNet >= 0 ? "text-income" : "text-expense"
                  }`}
                >
                  {formatCents(totalNet, { currency })}
                </td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>

      <section className="panel" aria-label="Category expense breakdown">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              Expense Breakdown{" "}
              {selectedMonth ? `(${selectedMonth})` : ""}
            </h2>
            <span className="panel-subtitle">
              Click a category to filter the ledger
            </span>
          </div>

          <select
            className="select-control mono"
            aria-label="Select month for category breakdown"
            value={selectedMonth ?? ""}
            onChange={(e) => onSelectMonth(e.target.value)}
          >
            {monthly.map((m) => (
              <option key={m.month} value={m.month}>
                {m.month}
              </option>
            ))}
          </select>
        </div>

        {breakdown.length === 0 ? (
          <div className="empty-state">
            <p className="empty-title">No expenses in {selectedMonth}</p>
            <p className="empty-copy">
              Only income entries were recorded during this month.
            </p>
          </div>
        ) : (
          <>
            <div className="breakdown-list">
              {breakdown.map((item) => (
                <button
                  key={item.category}
                  type="button"
                  className="breakdown-item"
                  onClick={() =>
                    selectedMonth &&
                    onInspectCategory(selectedMonth, item.category)
                  }
                >
                  <div className="breakdown-row-top">
                    <span className="breakdown-name">{item.category}</span>
                    <span className="breakdown-numbers">
                      <span className="text-expense">
                        {formatCents(item.amount_cents, { currency })}
                      </span>
                      <span className="breakdown-share">
                        {item.share_pct.toFixed(1)}%
                      </span>
                    </span>
                  </div>
                  <div className="breakdown-track" aria-hidden="true">
                    <div
                      className="breakdown-fill"
                      style={{
                        width: `${Math.max(item.share_pct, 2)}%`,
                      }}
                    />
                  </div>
                </button>
              ))}
            </div>
            <div className="ledger-footer">
              <span>Total monthly expenses</span>
              <strong className="mono text-expense">
                {formatCents(breakdownTotal, { currency })}
              </strong>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
