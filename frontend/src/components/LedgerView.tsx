import { ArrowUpDown, Pencil, Plus, Search, Trash2, X } from "lucide-react";
import { formatCents } from "../format";
import type {
  CurrencySymbol,
  TotalsSummary,
  Transaction,
  TransactionFilters,
} from "../types";

interface LedgerViewProps {
  transactions: Transaction[];
  filteredTotals: TotalsSummary;
  totalRecordCount: number;
  categories: string[];
  months: string[];
  filters: TransactionFilters;
  currency: CurrencySymbol;
  loading: boolean;
  onFiltersChange: (next: TransactionFilters) => void;
  onResetFilters: () => void;
  onAddClick: () => void;
  onEditClick: (tx: Transaction) => void;
  onDeleteClick: (tx: Transaction) => void;
}

export function LedgerView({
  transactions,
  filteredTotals,
  totalRecordCount,
  categories,
  months,
  filters,
  currency,
  loading,
  onFiltersChange,
  onResetFilters,
  onAddClick,
  onEditClick,
  onDeleteClick,
}: LedgerViewProps) {
  const hasActiveFilters =
    filters.q.trim() !== "" ||
    filters.category !== "" ||
    filters.kind !== "all" ||
    filters.month !== "";

  const netClass =
    filteredTotals.balance > 0
      ? "text-income"
      : filteredTotals.balance < 0
      ? "text-expense"
      : "";

  return (
    <section className="panel" aria-label="Transactions ledger">
      <div className="toolbar">
        <div className="search-box">
          <Search size={14} className="search-icon" aria-hidden="true" />
          <input
            type="search"
            className="input-control"
            placeholder="Search description, category, or #ID..."
            aria-label="Search transactions"
            value={filters.q}
            onChange={(e) =>
              onFiltersChange({ ...filters, q: e.target.value })
            }
          />
        </div>

        <select
          className="select-control"
          aria-label="Filter by category"
          value={filters.category}
          onChange={(e) =>
            onFiltersChange({ ...filters, category: e.target.value })
          }
        >
          <option value="">All categories</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat}
            </option>
          ))}
        </select>

        <select
          className="select-control"
          aria-label="Filter by month"
          value={filters.month}
          onChange={(e) =>
            onFiltersChange({ ...filters, month: e.target.value })
          }
        >
          <option value="">All months</option>
          {months.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>

        <div className="kind-pills" role="group" aria-label="Filter by type">
          {(["all", "income", "expense"] as const).map((kindOption) => (
            <button
              key={kindOption}
              type="button"
              className={`kind-pill ${
                filters.kind === kindOption ? "is-active" : ""
              }`}
              onClick={() => onFiltersChange({ ...filters, kind: kindOption })}
            >
              {kindOption === "all"
                ? "All"
                : kindOption === "income"
                ? "Income"
                : "Expenses"}
            </button>
          ))}
        </div>

        <button
          type="button"
          className="btn-ghost"
          onClick={() =>
            onFiltersChange({
              ...filters,
              sort: filters.sort === "desc" ? "asc" : "desc",
            })
          }
          title="Toggle chronological sort order"
        >
          <ArrowUpDown size={13} aria-hidden="true" />
          {filters.sort === "desc" ? "Newest" : "Oldest"}
        </button>

        {hasActiveFilters && (
          <button
            type="button"
            className="btn-ghost"
            onClick={onResetFilters}
          >
            <X size={13} aria-hidden="true" />
            Clear
          </button>
        )}
      </div>

      {transactions.length === 0 && !loading ? (
        totalRecordCount === 0 ? (
          <div className="empty-state">
            <p className="empty-title">No transactions recorded yet</p>
            <p className="empty-copy">
              Add your first income or expense entry to start tracking balances
              and monthly spending distribution.
            </p>
            <button type="button" className="btn-primary" onClick={onAddClick}>
              <Plus size={15} aria-hidden="true" />
              Record transaction
            </button>
          </div>
        ) : (
          <div className="empty-state">
            <p className="empty-title">No matching transactions</p>
            <p className="empty-copy">
              No records match the active search or filter criteria.
            </p>
            <button
              type="button"
              className="btn-secondary"
              onClick={onResetFilters}
            >
              Clear filters
            </button>
          </div>
        )
      ) : (
        <>
          <div className="table-scroll">
            <table className="ledger-table">
              <thead>
                <tr>
                  <th className="col-id">ID</th>
                  <th className="col-date">Date</th>
                  <th>Category</th>
                  <th>Description</th>
                  <th>Type</th>
                  <th className="col-right col-amount">Amount</th>
                  <th className="col-actions">Actions</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((tx) => {
                  const isIncome = tx.kind === "income";
                  return (
                    <tr key={tx.id}>
                      <td className="col-id mono">#{tx.id}</td>
                      <td className="col-date mono">{tx.date}</td>
                      <td>
                        <span className="category-tag" title={tx.category}>
                          {tx.category}
                        </span>
                      </td>
                      <td
                        className={`description-cell ${
                          tx.description ? "" : "description-empty"
                        }`}
                        title={tx.description || undefined}
                      >
                        {tx.description || "—"}
                      </td>
                      <td>
                        <span
                          className={`kind-badge ${
                            isIncome
                              ? "kind-badge--income"
                              : "kind-badge--expense"
                          }`}
                        >
                          {tx.kind}
                        </span>
                      </td>
                      <td
                        className={`col-right col-amount mono ${
                          isIncome ? "text-income" : "text-expense"
                        }`}
                      >
                        {isIncome ? "+" : "-"}
                        {formatCents(tx.amount_cents, { currency })}
                      </td>
                      <td className="col-actions">
                        <button
                          type="button"
                          className="icon-btn"
                          aria-label={`Edit transaction #${tx.id}`}
                          title="Edit"
                          onClick={() => onEditClick(tx)}
                        >
                          <Pencil size={14} aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          className="icon-btn icon-btn--danger"
                          aria-label={`Delete transaction #${tx.id}`}
                          title="Delete"
                          onClick={() => onDeleteClick(tx)}
                        >
                          <Trash2 size={14} aria-hidden="true" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="ledger-footer">
            <span>
              Showing <strong className="mono">{filteredTotals.count}</strong>{" "}
              {filteredTotals.count === 1 ? "transaction" : "transactions"}
              {hasActiveFilters ? ` (filtered from ${totalRecordCount})` : ""}
            </span>
            <div className="footer-metrics">
              <span className="footer-metric">
                Income:{" "}
                <strong className="text-income">
                  {formatCents(filteredTotals.income, { currency })}
                </strong>
              </span>
              <span className="footer-metric">
                Expenses:{" "}
                <strong className="text-expense">
                  {formatCents(filteredTotals.expense, { currency })}
                </strong>
              </span>
              <span className="footer-metric">
                Net:{" "}
                <strong className={netClass}>
                  {formatCents(filteredTotals.balance, { currency })}
                </strong>
              </span>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
