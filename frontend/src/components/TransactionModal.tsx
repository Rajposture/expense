import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import {
  MAX_CATEGORY_LENGTH,
  MAX_DESCRIPTION_LENGTH,
  centsToInput,
  todayISO,
  validateTransactionForm,
} from "../format";
import type { Transaction, TransactionPayload } from "../types";

interface TransactionModalProps {
  mode: "add" | "edit";
  initial?: Transaction | null;
  knownCategories: string[];
  submitting: boolean;
  serverError: string | null;
  serverFieldErrors: Record<string, string>;
  onClose: () => void;
  onSubmit: (payload: TransactionPayload) => void;
}

export function TransactionModal({
  mode,
  initial,
  knownCategories,
  submitting,
  serverError,
  serverFieldErrors,
  onClose,
  onSubmit,
}: TransactionModalProps) {
  const [form, setForm] = useState<TransactionPayload>(() =>
    initial
      ? {
          kind: initial.kind,
          amount: centsToInput(initial.amount_cents),
          date: initial.date,
          category: initial.category,
          description: initial.description,
        }
      : {
          kind: "expense",
          amount: "",
          date: todayISO(),
          category: "",
          description: "",
        }
  );
  const [clientErrors, setClientErrors] = useState<
    Partial<Record<keyof TransactionPayload, string>>
  >({});
  const amountInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    amountInputRef.current?.focus();
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !submitting) {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, submitting]);

  const mergedErrors = { ...clientErrors, ...serverFieldErrors };

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errors = validateTransactionForm(form);
    if (Object.keys(errors).length > 0) {
      setClientErrors(errors);
      return;
    }
    setClientErrors({});
    onSubmit({
      kind: form.kind,
      amount: form.amount.trim(),
      date: form.date.trim(),
      category: form.category.trim().replace(/\s+/g, " "),
      description: form.description.trim().replace(/\s+/g, " "),
    });
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="tx-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget && !submitting) onClose();
      }}
    >
      <div className="modal-card">
        <div className="modal-header">
          <h2 id="tx-modal-title" className="modal-title">
            {mode === "add"
              ? "Record Transaction"
              : `Edit Transaction #${initial?.id}`}
          </h2>
          <button
            type="button"
            className="icon-btn"
            aria-label="Close dialog"
            onClick={onClose}
            disabled={submitting}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={handleSubmit} noValidate>
          <div className="modal-body">
            {serverError && Object.keys(serverFieldErrors).length === 0 && (
              <div className="banner-error">{serverError}</div>
            )}

            <div className="field-group">
              <span className="field-label">Type</span>
              <div className="segmented-type" role="group" aria-label="Transaction type">
                <button
                  type="button"
                  className={`segmented-type-btn ${
                    form.kind === "expense" ? "is-expense" : ""
                  }`}
                  onClick={() => setForm({ ...form, kind: "expense" })}
                >
                  Expense
                </button>
                <button
                  type="button"
                  className={`segmented-type-btn ${
                    form.kind === "income" ? "is-income" : ""
                  }`}
                  onClick={() => setForm({ ...form, kind: "income" })}
                >
                  Income
                </button>
              </div>
              {mergedErrors.kind && (
                <span className="field-error">{mergedErrors.kind}</span>
              )}
            </div>

            <div className="field-row-2">
              <div className="field-group">
                <div className="field-label-row">
                  <label htmlFor="tx-amount" className="field-label">
                    Amount
                  </label>
                  <span className="field-hint">e.g. 1,250.50</span>
                </div>
                <input
                  ref={amountInputRef}
                  id="tx-amount"
                  type="text"
                  inputMode="decimal"
                  className={`field-input mono ${
                    mergedErrors.amount ? "is-invalid" : ""
                  }`}
                  placeholder="0.00"
                  value={form.amount}
                  onChange={(e) => {
                    setForm({ ...form, amount: e.target.value });
                    if (clientErrors.amount) {
                      setClientErrors({ ...clientErrors, amount: undefined });
                    }
                  }}
                />
                {mergedErrors.amount && (
                  <span className="field-error">{mergedErrors.amount}</span>
                )}
              </div>

              <div className="field-group">
                <div className="field-label-row">
                  <label htmlFor="tx-date" className="field-label">
                    Date
                  </label>
                  <button
                    type="button"
                    className="field-hint"
                    style={{
                      background: "none",
                      border: "none",
                      padding: 0,
                      textDecoration: "underline",
                    }}
                    onClick={() => setForm({ ...form, date: todayISO() })}
                  >
                    Today
                  </button>
                </div>
                <input
                  id="tx-date"
                  type="date"
                  className={`field-input mono ${
                    mergedErrors.date ? "is-invalid" : ""
                  }`}
                  value={form.date}
                  onChange={(e) => {
                    setForm({ ...form, date: e.target.value });
                    if (clientErrors.date) {
                      setClientErrors({ ...clientErrors, date: undefined });
                    }
                  }}
                />
                {mergedErrors.date && (
                  <span className="field-error">{mergedErrors.date}</span>
                )}
              </div>
            </div>

            <div className="field-group">
              <div className="field-label-row">
                <label htmlFor="tx-category" className="field-label">
                  Category
                </label>
                <span className="field-hint">
                  {form.category.trim().length}/{MAX_CATEGORY_LENGTH}
                </span>
              </div>
              <input
                id="tx-category"
                type="text"
                list="known-categories-list"
                maxLength={MAX_CATEGORY_LENGTH}
                className={`field-input ${
                  mergedErrors.category ? "is-invalid" : ""
                }`}
                placeholder="Food, Rent, Salary, Utilities..."
                value={form.category}
                onChange={(e) => {
                  setForm({ ...form, category: e.target.value });
                  if (clientErrors.category) {
                    setClientErrors({ ...clientErrors, category: undefined });
                  }
                }}
              />
              <datalist id="known-categories-list">
                {knownCategories.map((cat) => (
                  <option key={cat} value={cat} />
                ))}
              </datalist>
              {knownCategories.length > 0 && (
                <div className="category-chips">
                  {knownCategories.slice(0, 8).map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      className="category-chip"
                      onClick={() => {
                        setForm({ ...form, category: cat });
                        if (clientErrors.category) {
                          setClientErrors({
                            ...clientErrors,
                            category: undefined,
                          });
                        }
                      }}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              )}
              {mergedErrors.category && (
                <span className="field-error">{mergedErrors.category}</span>
              )}
            </div>

            <div className="field-group">
              <div className="field-label-row">
                <label htmlFor="tx-description" className="field-label">
                  Description <span className="field-hint">(optional)</span>
                </label>
                <span className="field-hint">
                  {form.description.length}/{MAX_DESCRIPTION_LENGTH}
                </span>
              </div>
              <input
                id="tx-description"
                type="text"
                maxLength={MAX_DESCRIPTION_LENGTH}
                className={`field-input ${
                  mergedErrors.description ? "is-invalid" : ""
                }`}
                placeholder="Merchant, note, or reference"
                value={form.description}
                onChange={(e) => {
                  setForm({ ...form, description: e.target.value });
                  if (clientErrors.description) {
                    setClientErrors({
                      ...clientErrors,
                      description: undefined,
                    });
                  }
                }}
              />
              {mergedErrors.description && (
                <span className="field-error">{mergedErrors.description}</span>
              )}
            </div>
          </div>

          <div className="modal-footer">
            <button
              type="button"
              className="btn-secondary"
              onClick={onClose}
              disabled={submitting}
            >
              Cancel
            </button>
            <button type="submit" className="btn-primary" disabled={submitting}>
              {submitting
                ? "Saving..."
                : mode === "add"
                ? "Save Transaction"
                : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
