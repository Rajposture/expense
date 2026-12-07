"""Launch the connected Personal Expense Manager backend + web UI."""

import sys

from expense_tracker.cli import main

if __name__ == "__main__":
    sys.exit(main(["--web", "--open", *sys.argv[1:]]))
