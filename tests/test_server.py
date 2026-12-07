"""Integration tests for the HTTP API and static asset server."""

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from expense_tracker.server import ExpenseHTTPServer


class ServerTests(unittest.TestCase):
    def setUp(self):
        os.environ["EXPENSE_WEB_QUIET"] = "1"
        self.folder = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.folder.name, "test.db")
        self.static_dir = Path(self.folder.name) / "static"
        self.static_dir.mkdir()
        (self.static_dir / "index.html").write_text(
            "<!doctype html><html><body>Expense App</body></html>",
            encoding="utf-8",
        )
        self.server = ExpenseHTTPServer(
            ("127.0.0.1", 0), db_path=self.db_path, static_dir=self.static_dir
        )
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.folder.cleanup()

    def request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        extra_headers: dict[str, str] | None = None,
    ):
        url = f"http://127.0.0.1:{self.port}{path}"
        data = None
        headers = dict(extra_headers or {})
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = Request(url, data=data, method=method, headers=headers)
        try:
            with urlopen(req) as resp:
                raw = resp.read().decode("utf-8")
                parsed = (
                    json.loads(raw)
                    if resp.headers.get_content_type() == "application/json"
                    else raw
                )
                return resp.status, parsed, dict(resp.headers.items())
        except HTTPError as err:
            with err:
                raw = err.read().decode("utf-8")
                code = err.code
                resp_headers = dict(err.headers.items())
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = raw
            return code, parsed, resp_headers

    def test_health_and_static_index(self):
        status, payload, _ = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["count"], 0)

        status_html, html, _ = self.request("GET", "/")
        self.assertEqual(status_html, 200)
        self.assertIn("Expense App", html)

    def test_cors_allows_localhost_and_handles_options(self):
        origin = "http://localhost:5173"
        status, _, headers = self.request(
            "OPTIONS", "/api/transactions", extra_headers={"Origin": origin}
        )
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), origin)
        self.assertIn("PUT", headers.get("Access-Control-Allow-Methods", ""))

        # Non-local origins must not receive Access-Control-Allow-Origin
        status_ext, _, headers_ext = self.request(
            "GET", "/api/health", extra_headers={"Origin": "https://example.com"}
        )
        self.assertEqual(status_ext, 200)
        self.assertNotIn("Access-Control-Allow-Origin", headers_ext)

    def test_crud_summary_and_export_flow(self):
        status, created, _ = self.request(
            "POST",
            "/api/transactions",
            {
                "kind": "income",
                "amount": "1,500.00",
                "date": "2026-03-01",
                "category": "Salary",
                "description": "Monthly paycheck",
            },
        )
        self.assertEqual(status, 201)
        tx_id = created["transaction"]["id"]
        self.assertEqual(created["transaction"]["amount_cents"], 150000)

        # GET single transaction
        status, single, _ = self.request("GET", f"/api/transactions/{tx_id}")
        self.assertEqual(status, 200)
        self.assertEqual(single["transaction"]["category"], "Salary")

        status, exp_created, _ = self.request(
            "POST",
            "/api/transactions",
            {
                "kind": "expense",
                "amount": "45.50",
                "date": "2026-03-04",
                "category": "Food",
                "description": "Groceries",
            },
        )
        self.assertEqual(status, 201)
        exp_id = exp_created["transaction"]["id"]

        # Summary check
        status, summary, _ = self.request("GET", "/api/summary")
        self.assertEqual(status, 200)
        self.assertEqual(summary["totals"]["income"], 150000)
        self.assertEqual(summary["totals"]["expense"], 4550)
        self.assertEqual(summary["totals"]["balance"], 145450)
        self.assertEqual(summary["selected_month"], "2026-03")
        self.assertEqual(summary["category_breakdown"][0]["category"], "Food")

        # Filter check (case-insensitive)
        status, filtered, _ = self.request("GET", "/api/transactions?category=food")
        self.assertEqual(status, 200)
        self.assertEqual(len(filtered["transactions"]), 1)
        self.assertEqual(filtered["filtered_totals"]["expense"], 4550)

        # CSV export check
        status, csv_text, headers = self.request("GET", "/api/export.csv?category=food")
        self.assertEqual(status, 200)
        self.assertIn("text/csv", headers.get("Content-Type", ""))
        self.assertIn("ID,Date,Type,Amount,Category,Description", csv_text)
        self.assertIn("-45.50", csv_text)
        self.assertNotIn("Salary", csv_text)

        # Update check
        status, updated, _ = self.request(
            "PUT",
            f"/api/transactions/{exp_id}",
            {
                "kind": "expense",
                "amount": "50.00",
                "date": "2026-03-04",
                "category": "Food",
                "description": "Groceries and fruit",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated["transaction"]["amount_cents"], 5000)

        # Delete check
        status, deleted, _ = self.request("DELETE", f"/api/transactions/{tx_id}")
        self.assertEqual(status, 200)
        self.assertEqual(deleted["deleted"], tx_id)

    def test_validation_errors_return_400_with_fields(self):
        status, payload, _ = self.request(
            "POST",
            "/api/transactions",
            {
                "kind": "expense",
                "amount": "1,50",
                "date": "2026-02-30",
                "category": "   ",
                "description": "",
            },
        )
        self.assertEqual(status, 400)
        self.assertIn("fields", payload)
        self.assertIn("amount", payload["fields"])
        self.assertIn("date", payload["fields"])
        self.assertIn("category", payload["fields"])

    def test_missing_transaction_returns_404(self):
        status, _, _ = self.request("GET", "/api/transactions/999")
        self.assertEqual(status, 404)
        status, _, _ = self.request("DELETE", "/api/transactions/999")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
