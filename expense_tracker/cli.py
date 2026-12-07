"""Interactive command-line interface for the expense manager."""

import argparse
import sys
from datetime import date

from . import formatting as fmt
from . import ui
from . import validation as val
from .models import Transaction
from .storage import StorageError, TransactionStore

DEFAULT_DB = "expenses.db"


class Cancelled(Exception):
    """Raised when the user types 'cancel' at a prompt."""


def ask(label: str, parser, default: str | None = None, color: bool = False):
    """Prompt until parser accepts the input or the user types 'cancel'."""
    suffix = f" [{default}]" if default else ""
    while True:
        answer = input(f"{label}{suffix}: ").strip()
        if answer.lower() == "cancel":
            raise Cancelled
        if not answer and default is not None:
            answer = default
        try:
            return parser(answer)
        except val.ValidationError as exc:
            msg = ui.paint(f"  Invalid input: {exc}", ui.YELLOW, color=color)
            print(msg)


def confirm(question: str) -> bool:
    return input(f"{question} [y/N]: ").strip().lower() in ("y", "yes")


def _section(title: str, hint: str | None = None, color: bool = False) -> None:
    print()
    print(ui.paint(title, ui.BOLD, ui.CYAN, color=color))
    if hint:
        print(ui.paint(hint, ui.DIM, color=color))


def _show_known_categories(store: TransactionStore, color: bool = False) -> None:
    known = store.categories()
    if known:
        label = "  Existing categories: " + ", ".join(known)
        print(ui.paint(label, ui.DIM, color=color))


def _find_transaction(store: TransactionStore, color: bool = False) -> Transaction | None:
    tx_id = ask("Transaction ID", val.parse_id, color=color)
    tx = store.get(tx_id)
    if tx is None:
        print(ui.paint(f"No transaction with ID {tx_id}.", ui.YELLOW, color=color))
    return tx


def add_transaction(store: TransactionStore, color: bool = False) -> None:
    _section(
        "Add Transaction",
        "Type 'cancel' at any prompt to abort.",
        color=color,
    )
    kind = ask("Type (1 = income, 2 = expense)", val.parse_kind, color=color)
    amount = ask("Amount", val.parse_amount, color=color)
    when = ask(
        "Date (YYYY-MM-DD)",
        val.parse_date,
        default=date.today().isoformat(),
        color=color,
    )
    _show_known_categories(store, color=color)
    category = ask("Category", val.parse_category, color=color)
    description = ask(
        "Description (optional)", val.parse_description, default="", color=color
    )
    tx_id = store.add(Transaction(kind, amount, when, category, description))
    print(ui.paint(f"Saved transaction #{tx_id}.", ui.GREEN, color=color))


def view_all(store: TransactionStore, color: bool = False) -> None:
    _section("All Transactions", color=color)
    print(
        fmt.render_transactions(
            store.list_transactions(), color=color, show_footer=True
        )
    )


def edit_transaction(store: TransactionStore, color: bool = False) -> None:
    _section(
        "Edit Transaction",
        "Press Enter to keep the current value, or type 'cancel' to abort.",
        color=color,
    )
    if store.count() == 0:
        print("No transactions recorded yet.")
        return

    current = _find_transaction(store, color=color)
    if current is None:
        return

    print(fmt.render_transactions([current], color=color))
    updated = Transaction(
        id=current.id,
        kind=ask("Type", val.parse_kind, default=current.kind, color=color),
        amount_cents=ask(
            "Amount",
            val.parse_amount,
            default=fmt.cents_to_input(current.amount_cents),
            color=color,
        ),
        date=ask("Date", val.parse_date, default=current.date, color=color),
        category=_ask_category_for_edit(store, current.category, color=color),
        description=ask(
            "Description (- to clear)",
            lambda text: "" if text == "-" else val.parse_description(text),
            default=current.description,
            color=color,
        ),
    )
    if store.update(updated):
        print(ui.paint(f"Updated transaction #{updated.id}.", ui.GREEN, color=color))
    else:
        print(
            ui.paint(
                "Transaction no longer exists; nothing was changed.",
                ui.YELLOW,
                color=color,
            )
        )


def _ask_category_for_edit(
    store: TransactionStore, current_category: str, color: bool = False
) -> str:
    _show_known_categories(store, color=color)
    return ask("Category", val.parse_category, default=current_category, color=color)


def delete_transaction(store: TransactionStore, color: bool = False) -> None:
    _section("Delete Transaction", color=color)
    if store.count() == 0:
        print("No transactions recorded yet.")
        return

    current = _find_transaction(store, color=color)
    if current is None:
        return

    print(fmt.render_transactions([current], color=color))
    if confirm("Delete this transaction?"):
        store.delete(current.id)
        print(ui.paint(f"Deleted transaction #{current.id}.", ui.GREEN, color=color))
    else:
        print("Nothing was deleted.")


def show_totals(store: TransactionStore, color: bool = False) -> None:
    _section("Totals and Balance", color=color)
    print(fmt.render_totals(store.totals(), color=color))


def filter_by_category(store: TransactionStore, color: bool = False) -> None:
    _section("Filter by Category", color=color)
    if store.count() == 0:
        print("No transactions recorded yet.")
        return

    _show_known_categories(store, color=color)
    category = ask("Category to show", val.parse_category, color=color)
    matches = store.list_transactions(category)
    print(fmt.render_transactions(matches, color=color, show_footer=True))


def monthly_summary(store: TransactionStore, color: bool = False) -> None:
    _section("Monthly Summary", color=color)
    months = store.monthly_totals()
    print(fmt.render_monthly(months, color=color))
    if not months:
        return

    month = ask(
        "Month for category breakdown (YYYY-MM, Enter to skip)",
        lambda text: val.parse_month(text) if text else "",
        default="",
        color=color,
    )
    if month:
        print()
        print(
            fmt.render_category_breakdown(
                month, store.expenses_by_category(month), color=color
            )
        )


ACTIONS = {
    "1": add_transaction,
    "2": view_all,
    "3": edit_transaction,
    "4": delete_transaction,
    "5": show_totals,
    "6": filter_by_category,
    "7": monthly_summary,
}


def run(store: TransactionStore, color: bool = False) -> None:
    while True:
        print()
        try:
            print(fmt.render_menu(store.count(), store.totals(), color=color))
        except StorageError as exc:
            print(ui.paint(f"Error: {exc}", ui.RED, color=color))
            return

        choice = input("Choose an option: ").strip()
        if choice == "0":
            print("Goodbye.")
            return
        action = ACTIONS.get(choice)
        if action is None:
            print(
                ui.paint(
                    "Please choose a number from the menu (0-7).",
                    ui.YELLOW,
                    color=color,
                )
            )
            continue
        try:
            action(store, color=color)
        except Cancelled:
            print("Cancelled.")
        except StorageError as exc:
            print(ui.paint(f"Error: {exc}", ui.RED, color=color))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Personal Expense Manager CLI")
    parser.add_argument(
        "--db", default=DEFAULT_DB, help=f"SQLite database file (default: {DEFAULT_DB})"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color output",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Start the local React web UI server instead of the interactive CLI",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host interface for --web server (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for --web server (default: 8000)",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Automatically open the web UI in your default browser (with --web)",
    )
    args = parser.parse_args(argv)

    if args.web:
        from .server import serve

        try:
            return serve(db_path=args.db, host=args.host, port=args.port, open_browser=args.open)
        except (StorageError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    color = ui.supports_color(disable=args.no_color)

    try:
        store = TransactionStore(args.db)
    except StorageError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    try:
        run(store, color=color)
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
    finally:
        store.close()
    return 0
