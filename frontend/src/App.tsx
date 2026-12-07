import { useCallback, useEffect, useState } from "react";
import { BarChart3, Download, List, Plus, RefreshCw } from "lucide-react";
import {
  ApiRequestError,
  createTransaction,
  deleteTransaction,
  fetchHealth,
  fetchSummary,
  fetchTransactions,
  getExportCsvUrl,
  updateTransaction,
} from "./api";
import { DeleteDialog } from "./components/DeleteDialog";
import { LedgerView } from "./components/LedgerView";
import { MonthlyView } from "./components/MonthlyView";
import { SummaryStrip } from "./components/SummaryStrip";
import { TransactionModal } from "./components/TransactionModal";
import type {
  CurrencySymbol,
  SummaryResponse,
  Transaction,
  TransactionFilters,
  TransactionPayload,
  TransactionsResponse,
} from "./types";

type ActiveTab = "ledger" | "monthly";

const INITIAL_FILTERS: TransactionFilters = {
  q: "",
  category: "",
  kind: "all",
  month: "",
  sort: "desc",
};

const EMPTY_SUMMARY: SummaryResponse = {
  totals: { income: 0, expense: 0, balance: 0, count: 0 },
  categories: [],
  monthly: [],
  selected_month: null,
  category_breakdown: [],
};

const EMPTY_TRANSACTIONS: TransactionsResponse = {
  transactions: [],
  filtered_totals: { income: 0, expense: 0, balance: 0, count: 0 },
};

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("ledger");
  const [filters, setFilters] = useState<TransactionFilters>(INITIAL_FILTERS);
  const [selectedMonth, setSelectedMonth] = useState<string | null>(null);
  const [currency, setCurrency] = useState<CurrencySymbol>(() => {
    const saved = localStorage.getItem("expense_currency");
    if (saved === "₹" || saved === "$" || saved === "€" || saved === "£") {
      return saved;
    }
    return "";
  });

  const [dbName, setDbName] = useState<string>("expenses.db");
  const [apiConnected, setApiConnected] = useState<boolean>(true);
  const [summary, setSummary] = useState<SummaryResponse>(EMPTY_SUMMARY);
  const [ledger, setLedger] =
    useState<TransactionsResponse>(EMPTY_TRANSACTIONS);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const [modalState, setModalState] = useState<{
    open: boolean;
    mode: "add" | "edit";
    target: Transaction | null;
  }>({ open: false, mode: "add", target: null });
  const [deleteTarget, setDeleteTarget] = useState<Transaction | null>(null);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [modalError, setModalError] = useState<string | null>(null);
  const [modalFieldErrors, setModalFieldErrors] = useState<
    Record<string, string>
  >({});

  const showToast = useCallback((message: string) => {
    setToast(message);
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 2600);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const loadData = useCallback(async () => {
    try {
      const [txRes, sumRes] = await Promise.all([
        fetchTransactions(filters),
        fetchSummary(selectedMonth),
      ]);
      setLedger(txRes);
      setSummary(sumRes);
      setApiConnected(true);

      const availableMonths = sumRes.monthly.map((m) => m.month);
      if (selectedMonth && !availableMonths.includes(selectedMonth)) {
        setSelectedMonth(availableMonths[availableMonths.length - 1] ?? null);
      } else if (!selectedMonth && sumRes.selected_month) {
        setSelectedMonth(sumRes.selected_month);
      }

      setErrorBanner(null);
    } catch (err) {
      setApiConnected(false);
      const message =
        err instanceof Error ? err.message : "Failed to communicate with API.";
      setErrorBanner(message);
    } finally {
      setLoading(false);
    }
  }, [filters, selectedMonth]);

  useEffect(() => {
    fetchHealth()
      .then((h) => {
        setDbName(h.database);
        setApiConnected(h.ok);
      })
      .catch(() => setApiConnected(false));
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  function handleCurrencyChange(next: CurrencySymbol) {
    setCurrency(next);
    localStorage.setItem("expense_currency", next);
  }

  function openAddModal() {
    setModalError(null);
    setModalFieldErrors({});
    setModalState({ open: true, mode: "add", target: null });
  }

  function openEditModal(tx: Transaction) {
    setModalError(null);
    setModalFieldErrors({});
    setModalState({ open: true, mode: "edit", target: tx });
  }

  async function handleSaveTransaction(payload: TransactionPayload) {
    setSubmitting(true);
    setModalError(null);
    setModalFieldErrors({});
    try {
      if (modalState.mode === "add") {
        const created = await createTransaction(payload);
        showToast(`Saved transaction #${created.id}`);
      } else if (modalState.target) {
        const updated = await updateTransaction(modalState.target.id, payload);
        showToast(`Updated transaction #${updated.id}`);
      }
      setModalState({ open: false, mode: "add", target: null });
      await loadData();
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setModalError(err.message);
        setModalFieldErrors(err.fields);
      } else {
        setModalError("Could not save transaction.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    try {
      const deletedId = deleteTarget.id;
      await deleteTransaction(deletedId);
      setDeleteTarget(null);
      showToast(`Deleted transaction #${deletedId}`);
      await loadData();
    } catch (err) {
      setErrorBanner(
        err instanceof Error ? err.message : "Could not delete transaction."
      );
      setDeleteTarget(null);
    } finally {
      setSubmitting(false);
    }
  }

  function handleInspectCategory(month: string, category: string) {
    setFilters({
      ...INITIAL_FILTERS,
      month,
      category,
      kind: "expense",
    });
    setActiveTab("ledger");
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-group">
            <span className="brand-mark" aria-hidden="true">
              LE
            </span>
            <h1 className="brand-title">Personal Expense Manager</h1>
            <span
              className="db-badge"
              title={
                apiConnected
                  ? `Connected to SQLite backend: ${dbName}`
                  : "Backend disconnected"
              }
            >
              <span
                className={`db-dot ${apiConnected ? "" : "is-error"}`}
                aria-hidden="true"
              />
              {apiConnected ? dbName : "offline"}
            </span>
          </div>

          <div className="topbar-actions">
            <nav className="nav-tabs" aria-label="Primary views">
              <button
                type="button"
                className={`nav-tab ${activeTab === "ledger" ? "is-active" : ""}`}
                onClick={() => setActiveTab("ledger")}
              >
                <List size={14} aria-hidden="true" />
                Ledger
              </button>
              <button
                type="button"
                className={`nav-tab ${
                  activeTab === "monthly" ? "is-active" : ""
                }`}
                onClick={() => setActiveTab("monthly")}
              >
                <BarChart3 size={14} aria-hidden="true" />
                Monthly Analysis
              </button>
            </nav>

            <select
              className="currency-select mono"
              aria-label="Display currency symbol"
              title="Display currency prefix"
              value={currency}
              onChange={(e) =>
                handleCurrencyChange(e.target.value as CurrencySymbol)
              }
            >
              <option value="">1,000.00</option>
              <option value="₹">₹ 1,000.00</option>
              <option value="$">$ 1,000.00</option>
              <option value="€">€ 1,000.00</option>
              <option value="£">£ 1,000.00</option>
            </select>

            <a
              className="btn-secondary"
              href={getExportCsvUrl(filters)}
              download="expenses-export.csv"
              title="Export current transactions as CSV"
            >
              <Download size={14} aria-hidden="true" />
              Export
            </a>

            <button
              type="button"
              className="btn-primary"
              onClick={openAddModal}
            >
              <Plus size={15} aria-hidden="true" />
              Record
            </button>
          </div>
        </div>
      </header>

      <main className="main-container">
        {errorBanner && (
          <div className="banner-error" role="alert">
            <span>{errorBanner}</span>
            <div className="banner-actions">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => loadData()}
              >
                <RefreshCw size={13} aria-hidden="true" />
                Retry
              </button>
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setErrorBanner(null)}
              >
                Dismiss
              </button>
            </div>
          </div>
        )}

        <SummaryStrip totals={summary.totals} currency={currency} />

        {activeTab === "ledger" ? (
          <LedgerView
            transactions={ledger.transactions}
            filteredTotals={ledger.filtered_totals}
            totalRecordCount={summary.totals.count}
            categories={summary.categories}
            months={summary.monthly.map((m) => m.month)}
            filters={filters}
            currency={currency}
            loading={loading}
            onFiltersChange={setFilters}
            onResetFilters={() => setFilters(INITIAL_FILTERS)}
            onAddClick={openAddModal}
            onEditClick={openEditModal}
            onDeleteClick={setDeleteTarget}
          />
        ) : (
          <MonthlyView
            monthly={summary.monthly}
            selectedMonth={summary.selected_month}
            breakdown={summary.category_breakdown}
            currency={currency}
            onSelectMonth={(month) => setSelectedMonth(month)}
            onInspectCategory={handleInspectCategory}
          />
        )}
      </main>

      {toast && (
        <div className="toast-banner" role="status" aria-live="polite">
          {toast}
        </div>
      )}

      {modalState.open && (
        <TransactionModal
          mode={modalState.mode}
          initial={modalState.target}
          knownCategories={summary.categories}
          submitting={submitting}
          serverError={modalError}
          serverFieldErrors={modalFieldErrors}
          onClose={() =>
            setModalState({ open: false, mode: "add", target: null })
          }
          onSubmit={handleSaveTransaction}
        />
      )}

      {deleteTarget && (
        <DeleteDialog
          transaction={deleteTarget}
          currency={currency}
          submitting={submitting}
          onCancel={() => setDeleteTarget(null)}
          onConfirm={handleConfirmDelete}
        />
      )}
    </div>
  );
}

export default App;
