import { useEffect } from "react";
import { X } from "lucide-react";
import { formatCents } from "../format";
import type { CurrencySymbol, Transaction } from "../types";

interface DeleteDialogProps {
  transaction: Transaction;
  currency: CurrencySymbol;
  submitting: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export function DeleteDialog({
  transaction,
  currency,
  submitting,
  onCancel,
  onConfirm,
}: DeleteDialogProps) {
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !submitting) onCancel();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onCancel, submitting]);

  const isIncome = transaction.kind === "income";

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget && !submitting) onCancel();
      }}
    >
      <div className="modal-card">
        <div className="modal-header">
          <h2 id="delete-modal-title" className="modal-title">
            Delete Transaction #{transaction.id}?
          </h2>
          <button
            type="button"
            className="icon-btn"
            aria-label="Close dialog"
            onClick={onCancel}
            disabled={submitting}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <div className="modal-body">
          <p style={{ margin: 0, color: "var(--ink-secondary)" }}>
            This permanently removes the record from the SQLite database.
          </p>
          <div className="delete-preview">
            <span className="mono">{transaction.date}</span>
            <span
              className={`mono ${isIncome ? "text-income" : "text-expense"}`}
              style={{ fontWeight: 600 }}
            >
              {isIncome ? "+" : "-"}
              {formatCents(transaction.amount_cents, { currency })}
            </span>
            <span>{transaction.category}</span>
            <span style={{ color: "var(--ink-muted)" }}>
              {transaction.description || "No description"}
            </span>
          </div>
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="btn-secondary"
            onClick={onCancel}
            disabled={submitting}
          >
            Cancel
          </button>
          <button
            type="button"
            className="btn-danger"
            onClick={onConfirm}
            disabled={submitting}
          >
            {submitting ? "Deleting..." : "Delete Transaction"}
          </button>
        </div>
      </div>
    </div>
  );
}
