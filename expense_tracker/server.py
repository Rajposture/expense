"""Standard-library HTTP API and static asset server for the web UI.

Reuses TransactionStore and validation rules directly so the CLI and React UI
share one SQLite database and one source of truth for validation.
"""

import csv
import io
import json
import mimetypes
import os
import threading
import webbrowser
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from . import formatting as fmt
from . import validation as val
from .models import EXPENSE, INCOME, Transaction
from .storage import StorageError, TransactionStore

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_REQUEST_BYTES = 65_536

# Ensure modern web asset MIME types are registered across platforms (notably Windows).
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")


def _is_local_origin(origin: str) -> bool:
    """Allow CORS requests from local development servers (localhost / 127.0.0.1)."""
    parsed = urlparse(origin)
    return parsed.scheme in ("http", "https") and parsed.hostname in (
        "localhost",
        "127.0.0.1",
        "::1",
    )


class ExpenseHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer bound to a specific SQLite path and static root."""

    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        db_path: str,
        static_dir: Path = STATIC_DIR,
    ):
        self.db_path = db_path
        self.static_dir = Path(static_dir)
        super().__init__(server_address, ExpenseRequestHandler)


class RequestValidationError(Exception):
    """Raised when a JSON payload has one or more invalid fields."""

    def __init__(self, message: str, fields: dict[str, str] | None = None):
        super().__init__(message)
        self.message = message
        self.fields = fields or {}


def _parse_transaction_payload(payload: Any) -> Transaction:
    """Validate and normalize a create/update JSON body into a Transaction."""
    if not isinstance(payload, dict):
        raise RequestValidationError("Request body must be a JSON object.")

    fields: dict[str, str] = {}

    raw_kind = payload.get("kind", "")
    try:
        kind = val.parse_kind(str(raw_kind) if raw_kind is not None else "")
    except val.ValidationError as exc:
        fields["kind"] = str(exc)
        kind = EXPENSE

    raw_amount = payload.get("amount", "")
    amount_text = "" if raw_amount is None else str(raw_amount)
    try:
        amount_cents = val.parse_amount(amount_text)
    except val.ValidationError as exc:
        fields["amount"] = str(exc)
        amount_cents = 0

    raw_date = payload.get("date", "")
    try:
        tx_date = val.parse_date("" if raw_date is None else str(raw_date))
    except val.ValidationError as exc:
        fields["date"] = str(exc)
        tx_date = ""

    raw_category = payload.get("category", "")
    try:
        category = val.parse_category("" if raw_category is None else str(raw_category))
    except val.ValidationError as exc:
        fields["category"] = str(exc)
        category = ""

    raw_desc = payload.get("description", "")
    try:
        description = val.parse_description("" if raw_desc is None else str(raw_desc))
    except val.ValidationError as exc:
        fields["description"] = str(exc)
        description = ""

    if fields:
        first_message = next(iter(fields.values()))
        raise RequestValidationError(first_message, fields=fields)

    return Transaction(
        kind=kind,
        amount_cents=amount_cents,
        date=tx_date,
        category=category,
        description=description,
    )


def _compute_filtered_totals(transactions: list[Transaction]) -> dict[str, int]:
    income = sum(tx.amount_cents for tx in transactions if tx.kind == INCOME)
    expense = sum(tx.amount_cents for tx in transactions if tx.kind == EXPENSE)
    return {
        INCOME: income,
        EXPENSE: expense,
        "balance": income - expense,
        "count": len(transactions),
    }


def _safe_static_path(static_dir: Path, url_path: str) -> Path | None:
    """Resolve a URL path inside static_dir while blocking directory traversal."""
    root = static_dir.resolve()
    rel = unquote(url_path).lstrip("/")
    if not rel:
        candidate = root / "index.html"
    else:
        candidate = (root / rel).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate


class ExpenseRequestHandler(BaseHTTPRequestHandler):
    """Serves JSON API endpoints under /api/* and built React assets elsewhere."""

    server: ExpenseHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        if os.environ.get("EXPENSE_WEB_QUIET") == "1":
            return
        super().log_message(format, *args)

    def _send_cors_headers(self) -> None:
        origin = self.headers.get("Origin", "")
        if origin and _is_local_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header(
                "Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS"
            )
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status: HTTPStatus, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(
        self,
        status: HTTPStatus,
        message: str,
        fields: dict[str, str] | None = None,
    ) -> None:
        payload: dict[str, Any] = {"error": message}
        if fields:
            payload["fields"] = fields
        self._send_json(status, payload)

    def _read_json_body(self) -> Any:
        length_header = self.headers.get("Content-Length")
        if length_header is None:
            raise RequestValidationError("Content-Length header is required.")
        try:
            length = int(length_header)
        except ValueError:
            raise RequestValidationError("Invalid Content-Length header.") from None
        if length <= 0:
            raise RequestValidationError("Request body cannot be empty.")
        if length > MAX_REQUEST_BYTES:
            raise RequestValidationError("Request body is too large.")

        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise RequestValidationError("Request body must be valid JSON.") from None

    def _parse_tx_id_from_path(self, path: str) -> int | None:
        prefix = "/api/transactions/"
        if not path.startswith(prefix):
            return None
        tail = path[len(prefix) :].strip("/")
        if "/" in tail or not tail:
            return None
        try:
            return val.parse_id(tail)
        except val.ValidationError:
            return -1

    def _query_filtered_transactions(
        self, query: dict[str, list[str]]
    ) -> list[Transaction]:
        raw_category = (query.get("category", [""])[0] or "").strip()
        raw_kind = (query.get("kind", [""])[0] or "").strip()
        raw_month = (query.get("month", [""])[0] or "").strip()
        search_q = (query.get("q", [""])[0] or "").strip().lower()

        category: str | None = None
        if raw_category:
            category = val.parse_category(raw_category)

        kind_filter: str | None = None
        if raw_kind and raw_kind.lower() != "all":
            kind_filter = val.parse_kind(raw_kind)

        month_filter: str | None = None
        if raw_month and raw_month.lower() != "all":
            month_filter = val.parse_month(raw_month)

        with TransactionStore(self.server.db_path) as store:
            rows = store.list_transactions(category=category)

        if kind_filter is not None:
            rows = [tx for tx in rows if tx.kind == kind_filter]
        if month_filter is not None:
            rows = [tx for tx in rows if tx.date.startswith(month_filter)]
        if search_q:
            rows = [
                tx
                for tx in rows
                if (
                    search_q in tx.description.lower()
                    or search_q in tx.category.lower()
                    or search_q == str(tx.id)
                    or search_q == f"#{tx.id}"
                )
            ]

        sort_order = (query.get("sort", ["desc"])[0] or "desc").strip().lower()
        if sort_order != "asc":
            rows = list(reversed(rows))

        return rows

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._handle_health()
        elif path == "/api/transactions":
            self._handle_list_transactions(parse_qs(parsed.query))
        elif path.startswith("/api/transactions/"):
            tx_id = self._parse_tx_id_from_path(path)
            if tx_id is None:
                self._send_error_json(HTTPStatus.NOT_FOUND, "API endpoint not found.")
            elif tx_id < 1:
                self._send_error_json(
                    HTTPStatus.BAD_REQUEST,
                    "Transaction ID must be a positive whole number.",
                )
            else:
                self._handle_get_transaction(tx_id)
        elif path == "/api/summary":
            self._handle_summary(parse_qs(parsed.query))
        elif path == "/api/export.csv":
            self._handle_export_csv(parse_qs(parsed.query))
        elif path.startswith("/api/"):
            self._send_error_json(HTTPStatus.NOT_FOUND, "API endpoint not found.")
        else:
            self._serve_static(path)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/transactions":
            self._handle_create_transaction()
        else:
            self._send_error_json(HTTPStatus.NOT_FOUND, "API endpoint not found.")

    def do_PUT(self) -> None:
        path = urlparse(self.path).path
        tx_id = self._parse_tx_id_from_path(path)
        if tx_id is None:
            self._send_error_json(HTTPStatus.NOT_FOUND, "API endpoint not found.")
            return
        if tx_id < 1:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST, "Transaction ID must be a positive whole number."
            )
            return
        self._handle_update_transaction(tx_id)

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        tx_id = self._parse_tx_id_from_path(path)
        if tx_id is None:
            self._send_error_json(HTTPStatus.NOT_FOUND, "API endpoint not found.")
            return
        if tx_id < 1:
            self._send_error_json(
                HTTPStatus.BAD_REQUEST, "Transaction ID must be a positive whole number."
            )
            return
        self._handle_delete_transaction(tx_id)

    def _handle_health(self) -> None:
        try:
            with TransactionStore(self.server.db_path) as store:
                count = store.count()
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return
        self._send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "database": os.path.basename(self.server.db_path) or self.server.db_path,
                "count": count,
            },
        )

    def _handle_get_transaction(self, tx_id: int) -> None:
        try:
            with TransactionStore(self.server.db_path) as store:
                tx = store.get(tx_id)
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return
        if tx is None:
            self._send_error_json(
                HTTPStatus.NOT_FOUND, f"No transaction with ID {tx_id}."
            )
            return
        self._send_json(HTTPStatus.OK, {"transaction": asdict(tx)})

    def _handle_list_transactions(self, query: dict[str, list[str]]) -> None:
        try:
            rows = self._query_filtered_transactions(query)
        except val.ValidationError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            return
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return

        self._send_json(
            HTTPStatus.OK,
            {
                "transactions": [asdict(tx) for tx in rows],
                "filtered_totals": _compute_filtered_totals(rows),
            },
        )

    def _handle_export_csv(self, query: dict[str, list[str]]) -> None:
        try:
            rows = self._query_filtered_transactions(query)
        except val.ValidationError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
            return
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["ID", "Date", "Type", "Amount", "Category", "Description"])
        for tx in rows:
            signed_cents = tx.amount_cents if tx.kind == INCOME else -tx.amount_cents
            writer.writerow(
                [
                    tx.id,
                    tx.date,
                    tx.kind,
                    fmt.cents_to_input(signed_cents),
                    tx.category,
                    tx.description,
                ]
            )

        body = buf.getvalue().encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self._send_cors_headers()
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header(
            "Content-Disposition", 'attachment; filename="expenses-export.csv"'
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _handle_summary(self, query: dict[str, list[str]]) -> None:
        raw_month = (query.get("month", [""])[0] or "").strip()
        requested_month: str | None = None
        if raw_month:
            try:
                requested_month = val.parse_month(raw_month)
            except val.ValidationError as exc:
                self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
                return

        try:
            with TransactionStore(self.server.db_path) as store:
                totals = store.totals()
                count = store.count()
                categories = store.categories()
                monthly_map = store.monthly_totals()
                selected_month = requested_month or (
                    max(monthly_map.keys()) if monthly_map else None
                )
                breakdown_rows = (
                    store.expenses_by_category(selected_month)
                    if selected_month
                    else []
                )
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return

        monthly = [
            {
                "month": month,
                "income": vals[INCOME],
                "expense": vals[EXPENSE],
                "net": vals[INCOME] - vals[EXPENSE],
            }
            for month, vals in monthly_map.items()
        ]

        expense_total = sum(amount for _, amount in breakdown_rows)
        category_breakdown = [
            {
                "category": name,
                "amount_cents": amount,
                "share_pct": round((amount * 100.0 / expense_total), 1)
                if expense_total > 0
                else 0.0,
            }
            for name, amount in breakdown_rows
        ]

        self._send_json(
            HTTPStatus.OK,
            {
                "totals": {
                    INCOME: totals[INCOME],
                    EXPENSE: totals[EXPENSE],
                    "balance": totals[INCOME] - totals[EXPENSE],
                    "count": count,
                },
                "categories": categories,
                "monthly": monthly,
                "selected_month": selected_month,
                "category_breakdown": category_breakdown,
            },
        )

    def _handle_create_transaction(self) -> None:
        try:
            payload = self._read_json_body()
            tx = _parse_transaction_payload(payload)
        except RequestValidationError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, exc.message, exc.fields)
            return

        try:
            with TransactionStore(self.server.db_path) as store:
                tx_id = store.add(tx)
                created = store.get(tx_id)
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return

        self._send_json(HTTPStatus.CREATED, {"transaction": asdict(created)})

    def _handle_update_transaction(self, tx_id: int) -> None:
        try:
            payload = self._read_json_body()
            tx = _parse_transaction_payload(payload)
        except RequestValidationError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, exc.message, exc.fields)
            return

        tx.id = tx_id
        try:
            with TransactionStore(self.server.db_path) as store:
                updated_ok = store.update(tx)
                updated = store.get(tx_id) if updated_ok else None
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return

        if not updated_ok or updated is None:
            self._send_error_json(
                HTTPStatus.NOT_FOUND, f"No transaction with ID {tx_id}."
            )
            return

        self._send_json(HTTPStatus.OK, {"transaction": asdict(updated)})

    def _handle_delete_transaction(self, tx_id: int) -> None:
        try:
            with TransactionStore(self.server.db_path) as store:
                deleted = store.delete(tx_id)
        except StorageError as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))
            return

        if not deleted:
            self._send_error_json(
                HTTPStatus.NOT_FOUND, f"No transaction with ID {tx_id}."
            )
            return

        self._send_json(HTTPStatus.OK, {"deleted": tx_id})

    def _serve_static(self, url_path: str) -> None:
        static_dir = self.server.static_dir
        target = _safe_static_path(static_dir, url_path)
        if target is None:
            self.send_error(HTTPStatus.FORBIDDEN, "Access denied")
            return

        if target.is_dir():
            target = target / "index.html"

        if not target.is_file():
            if "." in Path(url_path).name:
                self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                return
            fallback = static_dir.resolve() / "index.html"
            if not fallback.is_file():
                body = (
                    "Web UI bundle not found. Build it with:\n"
                    "  cd frontend && npm install && npm run build\n"
                ).encode("utf-8")
                self.send_response(HTTPStatus.SERVICE_UNAVAILABLE)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            target = fallback

        mime_type, _ = mimetypes.guess_type(str(target))
        content_type = mime_type or "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type = f"{content_type}; charset=utf-8"

        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(
    db_path: str,
    host: str = "127.0.0.1",
    port: int = 8000,
    static_dir: Path = STATIC_DIR,
    open_browser: bool = False,
) -> int:
    """Validate database access and run the HTTP server until interrupted."""
    with TransactionStore(db_path):
        pass

    server = ExpenseHTTPServer((host, port), db_path=db_path, static_dir=static_dir)
    actual_host, actual_port = server.server_address
    url = f"http://{actual_host}:{actual_port}"
    print(f"Personal Expense Manager Web UI running at {url} (db: {db_path})")
    print("Press Ctrl+C to stop.")

    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()
    return 0
