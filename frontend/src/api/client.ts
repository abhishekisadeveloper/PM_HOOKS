/* Native fetch wrapper for the PM Hook API (roulbook.md §3).
   No Axios — just typed fetch + a typed ApiError. */

import type { ProjectResponse, TaskResponse, TaskListResponse } from "./types";

export class ApiError extends Error {
  readonly code: string;
  readonly details: Array<Record<string, unknown>> | null;

  constructor(
    message: string,
    { code = "UNKNOWN_ERROR", details = null }: { code?: string; details?: Array<Record<string, unknown>> | null } = {},
  ) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.details = details;
  }
}

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8000";

/* FastAPI routes are defined on "/" (e.g. @router.post("/")). Next's rewrite
   sends /api/:path* to the backend, so we keep the trailing slash to avoid a
   307 redirect that would bypass the proxy. */
function apiUrl(path: string): string {
  return `${BACKEND_URL}${path.endsWith("/") ? path : `${path}/`}`;
}

/* Parse the standard error envelope { success:false, error:{code, message}, details? } */
async function parseError(res: Response): Promise<ApiError> {
  let body: unknown;
  try {
    body = await res.json();
  } catch {
    body = null;
  }

  const message = (body as { error?: { message?: string }; message?: string } | null)
    ?.error?.message ?? (body as { message?: string } | null)?.message ?? `Request failed (${res.status})`;
  const code = (body as { error?: { code?: string } } | null)?.error?.code ?? "HTTP_ERROR";
  const details = (body as { details?: Array<Record<string, unknown>> } | null)?.details ?? null;

  return new ApiError(message, { code, details });
}

/* Core request. Throws ApiError on non-ok responses. Skips .json() on 204. */
async function request<T>(input: RequestInfo | URL, init?: RequestInit): Promise<T> {
  const res = await fetch(input, {
    headers: { "Content-Type": "application/json", Accept: "application/json", ...(init?.headers ?? {}) },
    ...init,
  });

  if (res.status === 204) {
    return undefined as unknown as T;
  }

  if (!res.ok) {
    throw await parseError(res);
  }

  const text = await res.text();
  if (!text) {
    return undefined as unknown as T;
  }
  return JSON.parse(text) as T;
}

export type { ProjectResponse, TaskResponse, TaskListResponse };

/** GET /api/projects/ → list of projects */
export function listProjects(): Promise<ProjectResponse[]> {
  return request<ProjectResponse[]>(apiUrl("/api/projects"));
}

/** GET /api/projects/{project_id}/tasks/?limit=100&offset=0 → paginated tasks */
export function listTasks(
  projectId: number | string,
  { limit = 100, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<TaskListResponse> {
  const url = new URL(apiUrl(`/api/projects/${projectId}/tasks`));
  url.searchParams.set("limit", String(limit));
  url.searchParams.set("offset", String(offset));
  return request<TaskListResponse>(url);
}
