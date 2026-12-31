/* Data Transfer Objects matching the FastAPI backend.
   Kept separate from the UI types in @/types so the screen can map DTOs → UI shapes. */

export type TaskStatus = "pending" | "in_progress" | "completed";

export interface ProjectResponse {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
}

export interface TaskResponse {
  id: number;
  project_id: number;
  title: string;
  description: string | null;
  status: TaskStatus;
  due_date: string | null; // ISO date (YYYY-MM-DD)
  created_at: string; // ISO-8601 datetime
}

export interface TaskListResponse {
  items: TaskResponse[];
  total: number;
  limit: number;
  offset: number;
}

/* Request bodies — mirror the Pydantic schemas on the backend. */

export interface CreateProjectRequest {
  name: string;
  description?: string | null;
}

export interface UpdateProjectRequest {
  name?: string;
  description?: string | null;
}

export interface CreateTaskRequest {
  title: string;
  description?: string | null;
  status?: TaskStatus;
  due_date?: string | null;
}

export interface UpdateTaskRequest {
  title?: string;
  description?: string | null;
  status?: TaskStatus;
  due_date?: string | null;
}

/* Chat request/response bodies — mirror the Pydantic schemas on the backend. */

export interface ChatMessageRequest {
  message: string;
  project_id: number;
}

export interface PendingActionResponse {
  id: string;
  tool_name: string;
  status: string;
  project_id: number;
  summary: string;
  expires_at: string; // ISO-8601 datetime
}

export interface ChatMessageResponse {
  success: boolean;
  response: string | null;
  tool_name: string | null;
  tool_result: Record<string, unknown> | null;
  pending_action: PendingActionResponse | null;
}

export interface ChatErrorDetail {
  code: string;
  message: string;
}

export interface ChatErrorResponse {
  success: false;
  error: ChatErrorDetail;
  details: Array<Record<string, unknown>> | null;
}
