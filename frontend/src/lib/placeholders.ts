/* TEMPORARY UI-ONLY PREVIEW FIXTURES — PM Hook Main Workspace screen.
   These mirror the demo data in the provided HTML so the UI can be built and reviewed
   before any backend wiring. Delete this file when API integration begins (roulbook.md §5). */

export type TaskStatus = "pending" | "in_progress" | "completed";

export type IconName =
  | "globe"
  | "api"
  | "shield"
  | "smartphone"
  | "folder"
  | "web";

export interface DemoProject {
  id: string;
  name: string;
  description: string;
  dotClass: string;
  icon: IconName;
}

export interface DemoTask {
  id: string;
  title: string;
  description: string;
  status: TaskStatus;
  dueDate: string;
  createdAt: string;
}

export interface DemoToolCall {
  name: string;
  summary: string;
  status: string;
  args: string;
  result: string;
}

export interface DemoPendingAction {
  id: string;
  title: string;
  description: string;
  targetTaskId?: string;
  status: "pending" | "executed" | "rejected";
  secondsLeft: number;
}

export interface DemoMessage {
  role: "user" | "assistant";
  text: string;
  tool?: DemoToolCall;
  pendingAction?: DemoPendingAction;
}

export interface DemoToast {
  id: number;
  message: string;
  type: "success" | "error" | "warning" | "info";
}

export const demoProjects: DemoProject[] = [
  {
    id: "proj-1",
    name: "Website Redesign",
    description: "Modernizing our website for better performance and UX.",
    dotClass: "bg-primary",
    icon: "web",
  },
  {
    id: "proj-2",
    name: "API v2 Migration",
    description: "Transitioning core endpoints to FastAPI with strict schema validation.",
    dotClass: "bg-on-surface-subtle",
    icon: "api",
  },
  {
    id: "proj-3",
    name: "Q1 Security Audit",
    description: "Reviewing human confirmation gateway TTLs and token scopes.",
    dotClass: "bg-on-surface-variant",
    icon: "shield",
  },
  {
    id: "proj-4",
    name: "Mobile Onboarding",
    description: "Streamlining first-run task creation for iOS and Android webviews.",
    dotClass: "bg-on-surface-muted",
    icon: "smartphone",
  },
];

export const demoTasksByProject: Record<string, DemoTask[]> = {
  "proj-1": [
    { id: "t-101", title: "Audit Core Web Vitals on landing routes", description: "Measure LCP, CLS, and INP across desktop and mobile viewports before asset refactor.", status: "completed", dueDate: "2026-12-22", createdAt: "2026-12-10" },
    { id: "t-102", title: "Implement responsive navigation shell", description: "Ensure sidebar collapses cleanly at 1024px and switches to drawer below 768px.", status: "in_progress", dueDate: "2026-12-28", createdAt: "2026-12-14" },
    { id: "t-103", title: "Optimize hero typography and spacing scale", description: "Align page headings to 24-26px Inter with 1.5 body line-height.", status: "in_progress", dueDate: "2026-12-29", createdAt: "2026-12-16" },
    { id: "t-104", title: "Migrate marketing icons to inline SVG", description: "Replace legacy icon sprites to reduce first-paint blocking requests.", status: "completed", dueDate: "2026-12-20", createdAt: "2026-12-11" },
    { id: "t-105", title: "Legacy Footer", description: "Outdated multi-column footer scheduled for removal after new nav ships.", status: "pending", dueDate: "2026-12-30", createdAt: "2026-12-18" },
    { id: "t-106", title: "Configure CDN cache headers for static assets", description: "Set immutable cache-control on versioned CSS and font bundles.", status: "in_progress", dueDate: "2026-12-31", createdAt: "2026-12-19" },
    { id: "t-107", title: "Verify WCAG AA contrast across status badges", description: "Validate Pending, In Progress, and Completed pills against white surfaces.", status: "completed", dueDate: "2026-12-21", createdAt: "2026-12-12" },
    { id: "t-108", title: "Prepare staging smoke tests for release", description: "Run Playwright checks on primary project and task flows.", status: "pending", dueDate: "2027-01-04", createdAt: "2026-12-23" },
  ],
  "proj-2": [
    { id: "t-201", title: "Define Pydantic schemas for task endpoints", description: "Ensure strict typing for status enums and ISO due dates.", status: "completed", dueDate: "2026-12-21", createdAt: "2026-12-08" },
    { id: "t-202", title: "Wire RQ worker for background LangGraph runs", description: "Offload long-running tool chains to Redis worker queue.", status: "in_progress", dueDate: "2026-12-30", createdAt: "2026-12-15" },
    { id: "t-203", title: "Enforce 5-minute TTL on pending_action rows", description: "Return HTTP 409 when expired confirmation tokens are submitted.", status: "pending", dueDate: "2027-01-02", createdAt: "2026-12-20" },
  ],
  "proj-3": [
    { id: "t-301", title: "Verify project_id injection in chat gateway", description: "Confirm backend overrides any client-supplied project scope.", status: "in_progress", dueDate: "2026-12-29", createdAt: "2026-12-17" },
    { id: "t-302", title: "Review SQLAlchemy connection pooling limits", description: "Prevent pool exhaustion under concurrent RQ jobs.", status: "pending", dueDate: "2027-01-05", createdAt: "2026-12-22" },
  ],
  "proj-4": [
    { id: "t-401", title: "Build Tasks / AI Chat segmented mobile bar", description: "Keep only one primary workspace visible on viewports below 768px.", status: "completed", dueDate: "2026-12-24", createdAt: "2026-12-12" },
    { id: "t-402", title: "Test bottom-sheet task details drawer", description: "Ensure comfortable tap targets on 390px screens.", status: "pending", dueDate: "2027-01-03", createdAt: "2026-12-21" },
  ],
};

export const demoChatsByProject: Record<string, DemoMessage[]> = {
  "proj-1": [
    { role: "user", text: "Create a task to configure CDN cache headers by Dec 31." },
    {
      role: "assistant",
      text: "I've created that task in Website Redesign.",
      tool: {
        name: "create_task",
        summary: "Created a task",
        status: "success",
        args: '{ "title": "Configure CDN cache headers for static assets", "status": "in_progress", "due_date": "2026-12-31" }',
        result: '{ "task_id": "t-106", "status": "created" }',
      },
    },
    { role: "user", text: "Also remove the Legacy Footer task, we no longer need it." },
    {
      role: "assistant",
      text: "Deleting a task is irreversible and requires your explicit approval.",
      pendingAction: {
        id: "act-901",
        title: 'Delete task "Legacy Footer"?',
        description: "This action will permanently remove the selected task from Website Redesign.",
        targetTaskId: "t-105",
        status: "pending",
        secondsLeft: 272,
      },
    },
  ],
};

export const promptSuggestions = [
  "Show my pending tasks.",
  "What needs attention?",
  "Create a new task.",
  "Summarize project progress.",
];
