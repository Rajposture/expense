"""Format domain data into terminal output. Pure functions: no I/O or SQL."""

from . import ui
from .models import EXPENSE, INCOME, Transaction


def format_cents(cents: int) -> str:
    """Format integer cents with thousands separators: 12345 -> '123.45'."""
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole:,}.{fraction:02d}"


def cents_to_input(cents: int) -> str:
    """Plain editable representation, e.g. 123456 -> '1234.56'."""
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}{whole}.{fraction:02d}"


def _clip(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    if width <= 3:
        return text[:width]
    return text[: width - 3] + "..."


def _amount_styled(cents: int, kind: str | None = None, color: bool = False) -> str:
    text = format_cents(cents)
    if kind == INCOME:
        return ui.paint(f"+{text}", ui.GREEN, color=color)
    if kind == EXPENSE:
        return ui.paint(f"-{text}", ui.RED, color=color)
    if cents > 0:
        return ui.paint(text, ui.GREEN, color=color)
    if cents < 0:
        return ui.paint(text, ui.RED, color=color)
    return text


def render_menu(tx_count: int, totals: dict[str, int], color: bool = False) -> str:
    balance = totals[INCOME] - totals[EXPENSE]
    status = (
        f"Records: {tx_count}   "
        f"Balance: {_amount_styled(balance, color=color)}"
    )
    items = [
        ui.paint(status, ui.DIM, color=color) if not color else status,
        "",
        "  1. Add transaction",
        "  2. View all transactions",
        "  3. Edit transaction",
        "  4. Delete transaction",
        "  5. Totals and balance",
        "  6. Filter by category",
        "  7. Monthly summary",
        "  0. Exit",
    ]
    return ui.render_panel("Personal Expense Manager", items, color=color)


def render_transactions(
    transactions: list[Transaction],
    color: bool = False,
    show_footer: bool = False,
) -> str:
    if not transactions:
        return "No transactions found."

    headers = ["ID", "Date", "Type", "Amount", "Category", "Description"]
    aligns = [">", "<", "<", ">", "<", "<"]
    rows = []
    for tx in transactions:
        kind_cell = ui.paint(
            tx.kind,
            ui.GREEN if tx.kind == INCOME else ui.RED,
            color=color,
        )
        rows.append(
            [
                str(tx.id),
                tx.date,
                kind_cell,
                _amount_styled(tx.amount_cents, kind=tx.kind, color=color),
                _clip(tx.category, 18),
                _clip(tx.description, 36),
            ]
        )

    table = ui.render_table(headers, rows, alignments=aligns, color=color)
    if not show_footer:
        return table

    income = sum(t.amount_cents for t in transactions if t.kind == INCOME)
    expense = sum(t.amount_cents for t in transactions if t.kind == EXPENSE)
    net = income - expense
    summary = (
        f"Showing {len(transactions)} transaction(s)  |  "
        f"Income: {ui.paint(format_cents(income), ui.GREEN, color=color)}  |  "
        f"Expenses: {ui.paint(format_cents(expense), ui.RED, color=color)}  |  "
        f"Net: {_amount_styled(net, color=color)}"
    )
    return f"{table}\n{summary}"


def render_totals(totals: dict[str, int], color: bool = False) -> str:
    income, expense = totals[INCOME], totals[EXPENSE]
    balance = income - expense
    rows = [
        [
            "Total income",
            ui.paint(format_cents(income), ui.GREEN, color=color),
        ],
        [
            "Total expenses",
            ui.paint(format_cents(expense), ui.RED, color=color),
        ],
    ]
    footer = [
        [
            ui.paint("Available balance", ui.BOLD, color=color),
            ui.paint(
                format_cents(balance),
                ui.BOLD,
                ui.GREEN if balance >= 0 else ui.RED,
                color=color,
            ),
        ]
    ]
    return ui.render_table(
        ["Metric", "Amount"],
        rows,
        alignments=["<", ">"],
        footer_rows=footer,
        color=color,
    )


def render_monthly(
    months: dict[str, dict[str, int]], color: bool = False
) -> str:
    if not months:
        return "No transactions found."

    headers = ["Month", "Income", "Expenses", "Net"]
    aligns = ["<", ">", ">", ">"]
    rows = []
    total_income = 0
    total_expense = 0
    for month, values in months.items():
        inc = values[INCOME]
        exp = values[EXPENSE]
        net = inc - exp
        total_income += inc
        total_expense += exp
        rows.append(
            [
                month,
                ui.paint(format_cents(inc), ui.GREEN, color=color),
                ui.paint(format_cents(exp), ui.RED, color=color),
                _amount_styled(net, color=color),
            ]
        )

    footer = [
        [
            ui.paint("Total", ui.BOLD, color=color),
            ui.paint(format_cents(total_income), ui.BOLD, ui.GREEN, color=color),
            ui.paint(format_cents(total_expense), ui.BOLD, ui.RED, color=color),
            ui.paint(
                format_cents(total_income - total_expense),
                ui.BOLD,
                ui.GREEN if total_income >= total_expense else ui.RED,
                color=color,
            ),
        ]
    ]
    return ui.render_table(
        headers, rows, alignments=aligns, footer_rows=footer, color=color
    )


def render_category_breakdown(
    month: str, rows: list[tuple[str, int]], color: bool = False
) -> str:
    if not rows:
        return f"No expenses recorded for {month}."

    total = sum(amount for _, amount in rows)
    bar_width = 16
    table_rows = []
    for name, amount in rows:
        share = amount * 100 / total
        filled = max(1, round(bar_width * amount / total)) if amount > 0 else 0
        bar = "█" * filled + "░" * (bar_width - filled)
        table_rows.append(
            [
                _clip(name, 20),
                ui.paint(format_cents(amount), ui.RED, color=color),
                f"{share:5.1f}%",
                ui.paint(bar, ui.CYAN, color=color),
            ]
        )

    footer = [
        [
            ui.paint("Total", ui.BOLD, color=color),
            ui.paint(format_cents(total), ui.BOLD, color=color),
            "100.0%",
            "",
        ]
    ]
    title = ui.paint(f"Expenses by category ({month})", ui.BOLD, color=color)
    table = ui.render_table(
        ["Category", "Amount", "Share", "Distribution"],
        table_rows,
        alignments=["<", ">", ">", "<"],
        footer_rows=footer,
        color=color,
    )
    return f"{title}\n{table}"
