/* Data Transfer Objects matching the FastAPI backend.
   Kept separate from the UI types in @/types so the screen can map DTOs → UI shapes. */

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
  status: "pending" | "in_progress" | "completed";
  due_date: string | null; // ISO date (YYYY-MM-DD)
  created_at: string; // ISO-8601 datetime
}

export interface TaskListResponse {
  items: TaskResponse[];
  total: number;
  limit: number;
  offset: number;
}

export interface ProjectTaskQuery {
  limit?: number;
  offset?: number;
  status?: string;
}
