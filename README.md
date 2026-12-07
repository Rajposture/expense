# Personal Expense Management System

Full-stack personal finance application (CLI + React Web UI + Python/SQLite REST API) built for **Lotus Intelligent Systems — Engineering Internship (Assignment 001)**.

Both the interactive terminal CLI and the web interface share the exact same SQLite database (`expenses.db`) and validation layer.

## Features

- **Full CRUD:** Add, view, edit, and delete income and expense transactions with strict validation.
- **Live Summary & Balance:** Real-time total income, total expenses, available balance, and net margin.
- **Filtering & Search:** Filter by category (case-insensitive), month, transaction type, or search by description/category/#ID.
- **Monthly Analysis:** Monthly cash-flow breakdown with interactive category expense distribution bars.
- **CSV Export:** Export the full or filtered ledger directly to CSV (`/api/export.csv`).
- **Dual Interface:** Run as a polished terminal CLI or as a local React web dashboard served by the Python backend.

## Requirements

- **Python 3.10+** (standard library only — zero Python package installs required).
- **Node.js 18+** *(optional — only needed if you modify and rebuild the React source in `frontend/`)*.

## Quick Start

### 1. Run the Connected Web App (Backend + Frontend)

One command starts the Python REST API and serves the pre-built React UI, opening your browser automatically:

```bash
python run_web.py
```

Or launch via `main.py` with custom options:

```bash
python main.py --web --port 8000 --open
```

### 2. Run the Interactive CLI

```bash
python main.py
```

### 3. Frontend Development Mode (Optional, Hot Reload)

Run the Python backend in Terminal 1:

```bash
python main.py --web --port 8000
```

Run the Vite dev server in Terminal 2 (proxies `/api/*` to `http://127.0.0.1:8000`, with localhost CORS enabled on the backend):

```bash
cd frontend
npm install
npm run dev
```

To rebuild the production bundle into `expense_tracker/static/`:

```bash
cd frontend
npm run build
```

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend health check, active DB name, record count |
| `GET` | `/api/transactions` | List transactions (supports `category`, `kind`, `month`, `q`, `sort`) |
| `GET` | `/api/transactions/<id>` | Fetch a single transaction by ID |
| `POST` | `/api/transactions` | Create a new transaction |
| `PUT` | `/api/transactions/<id>` | Update an existing transaction |
| `DELETE` | `/api/transactions/<id>` | Delete a transaction by ID |
| `GET` | `/api/summary` | Overall totals, categories, monthly totals, and category breakdown |
| `GET` | `/api/export.csv` | Download filtered transactions as CSV |

## Running Automated Tests

```bash
python -m unittest discover -s tests -v
```
