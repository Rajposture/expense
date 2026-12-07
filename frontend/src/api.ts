import type {
  HealthResponse,
  SummaryResponse,
  Transaction,
  TransactionFilters,
  TransactionPayload,
  TransactionsResponse,
} from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/$/, "");

function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

export class ApiRequestError extends Error {
  status: number;
  fields: Record<string, string>;

  constructor(
    message: string,
    status: number,
    fields: Record<string, string> = {}
  ) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.fields = fields;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiRequestError(
      "Cannot reach the backend API. Ensure the Python server is running (python main.py --web).",
      0
    );
  }

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const errObj =
      typeof data === "object" && data !== null
        ? (data as { error?: string; fields?: Record<string, string> })
        : {};
    throw new ApiRequestError(
      errObj.error || `Request failed (${response.status})`,
      response.status,
      errObj.fields ?? {}
    );
  }

  return data as T;
}

function buildFilterParams(filters: TransactionFilters): URLSearchParams {
  const params = new URLSearchParams();
  if (filters.category) params.set("category", filters.category);
  if (filters.kind !== "all") params.set("kind", filters.kind);
  if (filters.month) params.set("month", filters.month);
  if (filters.q.trim()) params.set("q", filters.q.trim());
  params.set("sort", filters.sort);
  return params;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/health");
}

export function fetchTransactions(
  filters: TransactionFilters
): Promise<TransactionsResponse> {
  const params = buildFilterParams(filters);
  return requestJson<TransactionsResponse>(
    `/api/transactions?${params.toString()}`
  );
}

export function getExportCsvUrl(filters: TransactionFilters): string {
  const params = buildFilterParams(filters);
  return apiUrl(`/api/export.csv?${params.toString()}`);
}

export function fetchSummary(month?: string | null): Promise<SummaryResponse> {
  const params = new URLSearchParams();
  if (month) params.set("month", month);
  const qs = params.toString();
  return requestJson<SummaryResponse>(qs ? `/api/summary?${qs}` : "/api/summary");
}

export async function createTransaction(
  payload: TransactionPayload
): Promise<Transaction> {
  const res = await requestJson<{ transaction: Transaction }>(
    "/api/transactions",
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
  return res.transaction;
}

export async function updateTransaction(
  id: number,
  payload: TransactionPayload
): Promise<Transaction> {
  const res = await requestJson<{ transaction: Transaction }>(
    `/api/transactions/${id}`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    }
  );
  return res.transaction;
}

export async function deleteTransaction(id: number): Promise<void> {
  await requestJson<{ deleted: number }>(`/api/transactions/${id}`, {
    method: "DELETE",
  });
}
