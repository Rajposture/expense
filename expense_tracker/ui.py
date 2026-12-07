"""Minimal terminal styling and box-drawing table primitives.

Uses only the Python standard library. ANSI color output is automatically
disabled when stdout is not a TTY or when the NO_COLOR environment variable
is set.
"""

import os
import re
import sys

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
CYAN = "\x1b[36m"


def supports_color(stream=None, disable: bool = False) -> bool:
    """Return True when ANSI colors should be emitted."""
    if disable or os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("FORCE_COLOR") not in (None, "", "0"):
        return True
    target = stream if stream is not None else sys.stdout
    is_tty = bool(getattr(target, "isatty", lambda: False)())
    if is_tty and os.name == "nt":
        # Enable VT100 escape processing on modern Windows consoles.
        os.system("")
    return is_tty


def paint(text: str, *codes: str, color: bool = False) -> str:
    if not color or not codes:
        return text
    return "".join(codes) + text + RESET


def visible_len(text: str) -> int:
    """Return display width ignoring ANSI escape sequences."""
    return len(_ANSI_RE.sub("", text))


def pad_cell(text: str, width: int, align: str = "<") -> str:
    """Pad a possibly ANSI-styled cell to an exact visible width."""
    pad = max(0, width - visible_len(text))
    if align == ">":
        return (" " * pad) + text
    if align == "^":
        left = pad // 2
        return (" " * left) + text + (" " * (pad - left))
    return text + (" " * pad)


def render_table(
    headers: list[str],
    rows: list[list[str]],
    alignments: list[str] | None = None,
    footer_rows: list[list[str]] | None = None,
    color: bool = False,
) -> str:
    """Render a clean Unicode box-drawing table with ANSI-safe column widths."""
    num_cols = len(headers)
    aligns = alignments or ["<"] * num_cols
    all_rows = [headers] + rows + (footer_rows or [])

    widths = [0] * num_cols
    for row in all_rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], visible_len(cell))

    def border(left: str, mid: str, right: str) -> str:
        line = left + mid.join("─" * (w + 2) for w in widths) + right
        return paint(line, DIM, color=color)

    def format_row(row: list[str], is_header: bool = False) -> str:
        sep = paint("│", DIM, color=color)
        cells = []
        for idx, cell in enumerate(row):
            padded = pad_cell(cell, widths[idx], aligns[idx])
            if is_header:
                padded = paint(padded, BOLD, CYAN, color=color)
            cells.append(f" {padded} ")
        return sep + sep.join(cells) + sep

    lines = [
        border("┌", "┬", "┐"),
        format_row(headers, is_header=True),
        border("├", "┼", "┤"),
    ]
    for row in rows:
        lines.append(format_row(row))
    if footer_rows:
        lines.append(border("├", "┼", "┤"))
        for row in footer_rows:
            lines.append(format_row(row))
    lines.append(border("└", "┴", "┘"))
    return "\n".join(lines)


def render_panel(title: str, body_lines: list[str], color: bool = False) -> str:
    """Render a compact bordered box for headers or summary blocks."""
    inner_width = max(
        [visible_len(title)] + [visible_len(line) for line in body_lines]
    )
    top = paint("┌" + "─" * (inner_width + 2) + "┐", DIM, color=color)
    mid = paint("├" + "─" * (inner_width + 2) + "┤", DIM, color=color)
    bot = paint("└" + "─" * (inner_width + 2) + "┘", DIM, color=color)
    bar = paint("│", DIM, color=color)

    styled_title = paint(pad_cell(title, inner_width), BOLD, CYAN, color=color)
    lines = [top, f"{bar} {styled_title} {bar}", mid]
    for line in body_lines:
        lines.append(f"{bar} {pad_cell(line, inner_width)} {bar}")
    lines.append(bot)
    return "\n".join(lines)
