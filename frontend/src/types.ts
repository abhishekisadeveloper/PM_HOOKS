export type TaskStatus = "pending" | "in_progress" | "completed";

export type IconName =
  | "globe"
  | "api"
  | "shield"
  | "smartphone"
  | "folder"
  | "web";

export interface Project {
  id: string;
  name: string;
  description: string;
  dotClass: string;
  icon: IconName;
}

export interface Task {
  id: string;
  title: string;
  description: string;
  status: TaskStatus;
  dueDate: string;
  createdAt: string;
}

export interface ToolCall {
  name: string;
  summary: string;
  status: string;
  args: string;
  result: string;
}

export interface PendingAction {
  id: string;
  title: string;
  description: string;
  targetTaskId?: string;
  status: "pending" | "executed" | "rejected" | "expired" | "failed";
  secondsLeft: number;
  error?: string;
}

export interface Message {
  role: "user" | "assistant";
  text: string;
  tool?: ToolCall;
  pendingAction?: PendingAction;
}

export interface Toast {
  id: number;
  message: string;
  type: ToastType;
}

export type ToastType = "success" | "error" | "warning" | "info";
