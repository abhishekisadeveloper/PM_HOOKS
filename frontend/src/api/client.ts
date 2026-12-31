/* Native fetch wrapper for the PM Hook API (roulbook.md §3).
   No Axios — just typed fetch + a typed ApiError. */

import type {
  ChatMessageResponse,
  ChatMessageRequest,
  CreateProjectRequest,
  CreateTaskRequest,
  PendingActionResponse,
  ProjectResponse,
  TaskListResponse,
  TaskResponse,
  UpdateProjectRequest,
  UpdateTaskRequest,
} from "./types";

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

/* Build the absolute backend URL. FastAPI routes are inconsistent about trailing
   slashes: collection routes ("/") need one, item routes ("/{id}") don't. Each
   caller passes the exact path so we never trigger a 307 redirect that bypasses
   the Next proxy. */
function apiUrl(path: string): string {
  return `${BACKEND_URL}${path}`;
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

export type {
  ChatMessageResponse,
  PendingActionResponse,
  ChatMessageRequest,
};

/** GET /api/projects/ → list of projects */
export function listProjects(): Promise<ProjectResponse[]> {
  return request<ProjectResponse[]>(apiUrl("/api/projects/"));
}

/** GET /api/projects/{project_id}/tasks/?limit=100&offset=0 → paginated tasks */
export function listTasks(
  projectId: number | string,
  { limit = 100, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<TaskListResponse> {
  const url = new URL(apiUrl(`/api/projects/${projectId}/tasks/`));
  url.searchParams.set("limit", String(limit));
  url.searchParams.set("offset", String(offset));
  return request<TaskListResponse>(url);
}

/* ---- Mutations ---- */

/** POST /api/projects/ → create project */
export function createProject(body: CreateProjectRequest): Promise<ProjectResponse> {
  return request<ProjectResponse>(apiUrl("/api/projects/"), {
    method: "POST",
    body: JSON.stringify(body),
  });
}

/** PATCH /api/projects/{project_id} → update project (no trailing slash) */
export function updateProject(
  projectId: number | string,
  body: UpdateProjectRequest,
): Promise<ProjectResponse> {
  return request<ProjectResponse>(apiUrl(`/api/projects/${projectId}`), {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

/** DELETE /api/projects/{project_id} → delete project (204, no trailing slash) */
export function deleteProject(projectId: number | string): Promise<void> {
  return request<void>(apiUrl(`/api/projects/${projectId}`), {
    method: "DELETE",
  });
}

/** POST /api/projects/{project_id}/tasks/ → create task */
export function createTask(
  projectId: number | string,
  body: CreateTaskRequest,
): Promise<TaskResponse> {
  return request<TaskResponse>(apiUrl(`/api/projects/${projectId}/tasks/`), {
    method: "POST",
    body: JSON.stringify(body),
  });
}

/** PATCH /api/projects/{project_id}/tasks/{task_id} → update task (no trailing slash) */
export function updateTask(
  projectId: number | string,
  taskId: number | string,
  body: UpdateTaskRequest,
): Promise<TaskResponse> {
  return request<TaskResponse>(
    apiUrl(`/api/projects/${projectId}/tasks/${taskId}`),
    {
      method: "PATCH",
      body: JSON.stringify(body),
    },
  );
}

/** DELETE /api/projects/{project_id}/tasks/{task_id} → delete task (204, no trailing slash) */
export function deleteTask(
  projectId: number | string,
  taskId: number | string,
): Promise<void> {
  return request<void>(
    apiUrl(`/api/projects/${projectId}/tasks/${taskId}`),
    { method: "DELETE" },
  );
}

/* ---- Chat ---- */

/** POST /api/chat/messages → send user message to assistant */
export function sendChatMessage(
  projectId: number | string,
  message: string,
): Promise<ChatMessageResponse> {
  const body: ChatMessageRequest = { message, project_id: Number(projectId) };
  return request<ChatMessageResponse>(apiUrl("/api/chat/messages"), {
    method: "POST",
    body: JSON.stringify(body),
  });
}

/** POST /api/chat/actions/{id}/confirm → confirm pending action */
export function confirmAction(
  actionId: string,
  projectId: number | string,
): Promise<ChatMessageResponse> {
  return request<ChatMessageResponse>(
    apiUrl(`/api/chat/actions/${actionId}/confirm`),
    {
      method: "POST",
      body: JSON.stringify({ project_id: Number(projectId) }),
    },
  );
}

/** POST /api/chat/actions/{id}/reject → reject pending action */
export function rejectAction(
  actionId: string,
  projectId: number | string,
): Promise<ChatMessageResponse> {
  return request<ChatMessageResponse>(
    apiUrl(`/api/chat/actions/${actionId}/reject`),
    {
      method: "POST",
      body: JSON.stringify({ project_id: Number(projectId) }),
    },
  );
}
