"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Button } from "@/components/atoms/Button";
import { Icon } from "@/components/atoms/Icon";
import { Pagination } from "@/components/molecules/Pagination";
import { ProjectSidebar } from "@/components/organisms/ProjectSidebar";
import { ProjectHeader } from "@/components/organisms/ProjectHeader";
import { ProjectStatsBar } from "@/components/organisms/ProjectStatsBar";
import { TaskToolbar } from "@/components/organisms/TaskToolbar";
import { TaskListView } from "@/components/organisms/TaskListView";
import { TaskBoardView } from "@/components/organisms/TaskBoardView";
import { AssistantPanel } from "@/components/organisms/AssistantPanel";
import { TaskDetailsDrawer } from "@/components/organisms/TaskDetailsDrawer";
import { TaskFormModal, type TaskFormValue } from "@/components/organisms/TaskFormModal";
import { ProjectFormModal, type ProjectFormValue } from "@/components/organisms/ProjectFormModal";
import { DeleteProjectDialog } from "@/components/organisms/DeleteProjectDialog";
import { ToastContainer } from "@/components/organisms/ToastContainer";
import type { TaskFilter } from "@/components/molecules/FilterTabs";
import type { ViewMode } from "@/components/molecules/ViewToggle";
import type { Message, Project, Task, Toast } from "@/types";
import {
  ApiError,
  createProject,
  createTask,
  deleteProject,
  deleteTask,
  listProjects,
  listTasks,
  updateProject,
  updateTask,
  type ProjectResponse,
  type TaskResponse,
} from "@/api/client";

const PAGE_SIZE = 10;

/* Loads real projects and tasks from the FastAPI backend (roulbook.md §2).
   Still inline in this screen — no custom data hook yet. */
export function MainWorkspaceScreen() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasksByProject, setTasksByProject] = useState<Record<string, Task[]>>({});
  const [chatsByProject, setChatsByProject] = useState<Record<string, Message[]>>({});
  const [activeProjectId, setActiveProjectId] = useState<string>("");

  const [projectsLoading, setProjectsLoading] = useState(true);
  const [projectsError, setProjectsError] = useState<ApiError | null>(null);
  const [tasksLoading, setTasksLoading] = useState(false);
  const [tasksError, setTasksError] = useState<ApiError | null>(null);

  const [filter, setFilter] = useState<TaskFilter>("all");
  const [viewMode, setViewMode] = useState<ViewMode>("list");
  const [page, setPage] = useState(1);

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [assistantOpen, setAssistantOpen] = useState(true);
  const [assistantWidth, setAssistantWidth] = useState<number | null>(null);
  const [resizing, setResizing] = useState(false);
  const [mobileTab, setMobileTab] = useState<"tasks" | "chat">("tasks");

  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [editingTaskId, setEditingTaskId] = useState<string | null>(null);
  const [projectModalOpen, setProjectModalOpen] = useState(false);
  const [editingProjectId, setEditingProjectId] = useState<string | null>(null);
  const [deleteProjectName, setDeleteProjectName] = useState<string | null>(null);

  const [toasts, setToasts] = useState<Toast[]>([]);
  const toastId = useRef(0);

  const activeProject =
    activeProjectId ? projects.find((p) => p.id === activeProjectId) : undefined;
  const tasks = tasksByProject[activeProjectId] ?? [];
  const chat = chatsByProject[activeProjectId] ?? [];

  const filteredTasks = useMemo(
    () => (filter === "all" ? tasks : tasks.filter((t) => t.status === filter)),
    [tasks, filter],
  );
  const totalPages = Math.max(1, Math.ceil(filteredTasks.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const start = (safePage - 1) * PAGE_SIZE;
  const pageTasks = filteredTasks.slice(start, start + PAGE_SIZE);

  const editingTask = editingTaskId
    ? tasks.find((t) => t.id === editingTaskId) ?? null
    : null;
  const editingProject = editingProjectId
    ? projects.find((p) => p.id === editingProjectId) ?? null
    : null;
  const selectedTask = selectedTaskId
    ? tasks.find((t) => t.id === selectedTaskId) ?? null
    : null;

  function mapProject(dto: ProjectResponse): Project {
    return {
      id: String(dto.id),
      name: dto.name,
      description: dto.description ?? "",
      dotClass: "bg-primary",
      icon: "folder",
    };
  }

  function mapTask(dto: TaskResponse): Task {
    return {
      id: String(dto.id),
      title: dto.title,
      description: dto.description ?? "",
      status: dto.status,
      dueDate: dto.due_date ?? "",
      createdAt: dto.created_at.slice(0, 10),
    };
  }

  function showToast(message: string, type: Toast["type"] = "success") {
    const id = ++toastId.current;
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3200);
  }

  function retryProjects() {
    setProjectsLoading(true);
    setProjectsError(null);
    void listProjects()
      .then((response) => {
        setProjects(response.map(mapProject));
        if (!activeProjectId && response.length > 0) {
          setActiveProjectId(String(response[0].id));
        }
      })
      .catch((err) => {
        setProjectsError(err instanceof ApiError ? err : new ApiError("Failed to load projects", { code: "UNKNOWN" }));
      })
      .finally(() => setProjectsLoading(false));
  }

  function retryTasks() {
    setTasksLoading(true);
    setTasksError(null);
    void listTasks(activeProjectId)
      .then((response) => {
        setTasksByProject((prev) => ({ ...prev, [activeProjectId]: response.items.map(mapTask) }));
      })
      .catch((err) => {
        setTasksError(err instanceof ApiError ? err : new ApiError("Failed to load tasks", { code: "UNKNOWN" }));
      })
      .finally(() => setTasksLoading(false));
  }

  /* Per roulbook.md §3: every successful mutation calls refreshAll() so manual
     and AI-driven views never drift. Re-fetches projects and the active
     project's tasks, keeping state in sync with the server. */
  async function refreshAll() {
    setProjectsLoading(true);
    setTasksLoading(true);
    try {
      const response = await listProjects();
      setProjects(response.map(mapProject));
      if (!activeProjectId && response.length > 0) {
        setActiveProjectId(String(response[0].id));
      } else if (activeProjectId && /^\d+$/.test(activeProjectId)) {
        const taskResponse = await listTasks(activeProjectId);
        setTasksByProject((prev) => ({
          ...prev,
          [activeProjectId]: taskResponse.items.map(mapTask),
        }));
      }
    } catch (err) {
      showToast(
        err instanceof ApiError ? err.message : "Failed to refresh data.",
        "error",
      );
    } finally {
      setProjectsLoading(false);
      setTasksLoading(false);
    }
  }

  /* Mount: load the real projects list. Auto-select the first project so the
     workspace isn't blank when there's data already. */
  useEffect(() => {
    let cancelled = false;

    async function loadProjects() {
      setProjectsLoading(true);
      setProjectsError(null);
      try {
        const response = await listProjects();
        if (cancelled) return;
        setProjects(response.map(mapProject));
        if (!activeProjectId && response.length > 0) {
          setActiveProjectId(String(response[0].id));
        }
      } catch (err) {
        if (cancelled) return;
        setProjectsError(err instanceof ApiError ? err : new ApiError("Failed to load projects", { code: "UNKNOWN" }));
      } finally {
        if (!cancelled) setProjectsLoading(false);
      }
    }

    loadProjects();
    return () => {
      cancelled = true;
    };
  }, []);

  /* Whenever the active project changes, load that project's tasks.
     Skips local-only (non-numeric) IDs since creation isn't wired yet.
     Cancellation flag stops a slow previous fetch from clobbering newer data
     when the user switches projects quickly. */
  useEffect(() => {
    let cancelled = false;

    async function loadTasks() {
      // Only numeric IDs come from the backend; skip demo/local IDs.
      if (!/^\d+$/.test(activeProjectId)) {
        setTasksLoading(false);
        setTasksError(null);
        return;
      }

      setTasksLoading(true);
      setTasksError(null);
      try {
        const response = await listTasks(activeProjectId);
        if (cancelled) return;
        setTasksByProject((prev) => ({ ...prev, [activeProjectId]: response.items.map(mapTask) }));
      } catch (err) {
        if (cancelled) return;
        setTasksError(err instanceof ApiError ? err : new ApiError("Failed to load tasks", { code: "UNKNOWN" }));
      } finally {
        if (!cancelled) setTasksLoading(false);
      }
    }

    loadTasks();
    return () => {
      cancelled = true;
    };
  }, [activeProjectId]);

  function handleSelectProject(id: string) {
    const project = projects.find((p) => p.id === id);
    setActiveProjectId(id);
    setPage(1);
    setFilter("all");
    setChatsByProject((prev) => ({ ...prev, [id]: [] }));
    if (project) showToast(`Switched to ${project.name} (chat cleared for new scope)`, "info");
  }

  async function handleTaskSubmit(value: TaskFormValue) {
    if (!activeProjectId || !/^\d+$/.test(activeProjectId)) {
      showToast("Select a real project before adding tasks.", "warning");
      return;
    }

    try {
      if (editingTaskId) {
        await updateTask(activeProjectId, editingTaskId, {
          title: value.title,
          description: value.description ?? undefined,
          status: value.status,
          due_date: value.dueDate || null,
        });
      } else {
        await createTask(activeProjectId, {
          title: value.title,
          description: value.description ?? undefined,
          status: value.status,
          due_date: value.dueDate || null,
        });
      }
      setTaskModalOpen(false);
      setEditingTaskId(null);
      await refreshAll();
    } catch (err) {
      showToast(
        err instanceof ApiError ? err.message : "Failed to save task.",
        "error",
      );
    }
  }

  async function handleDeleteSelectedTask() {
    if (!activeProjectId || !selectedTaskId || !/^\d+$/.test(selectedTaskId)) return;

    try {
      await deleteTask(activeProjectId, selectedTaskId);
      setSelectedTaskId(null);
      await refreshAll();
    } catch (err) {
      showToast(
        err instanceof ApiError ? err.message : "Failed to delete task.",
        "error",
      );
    }
  }

  async function handleProjectSubmit(value: ProjectFormValue) {
    try {
      if (editingProjectId) {
        await updateProject(editingProjectId, {
          name: value.name,
          description: value.description ?? undefined,
        });
      } else {
        const created = await createProject({
          name: value.name,
          description: value.description ?? undefined,
        });
        setActiveProjectId(String(created.id));
      }
      setProjectModalOpen(false);
      setEditingProjectId(null);
      await refreshAll();
    } catch (err) {
      showToast(
        err instanceof ApiError ? err.message : "Failed to save project.",
        "error",
      );
    }
  }

  async function handleConfirmDeleteProject() {
    if (!activeProjectId || projects.length <= 1) {
      showToast("At least one project must remain.", "warning");
      setDeleteProjectName(null);
      return;
    }

    try {
      await deleteProject(activeProjectId);
      setDeleteProjectName(null);

      const remaining = projects.find((p) => p.id !== activeProjectId);
      setActiveProjectId(remaining?.id ?? "");
      await refreshAll();
    } catch (err) {
      showToast(
        err instanceof ApiError ? err.message : "Failed to delete project.",
        "error",
      );
    }
  }

  function handleSendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed) return;
    const allTasks = tasksByProject[activeProjectId] ?? [];
    const pendingCount = allTasks.filter((t) => t.status === "pending").length;
    const inProgressCount = allTasks.filter((t) => t.status === "in_progress").length;
    const completedCount = allTasks.filter((t) => t.status === "completed").length;

    const nextMessages: Message[] = [
      { role: "user", text: trimmed },
      {
        role: "assistant",
        text: `Here is the current status for this project: ${pendingCount} pending, ${inProgressCount} in progress, and ${completedCount} completed tasks.`,
        tool: {
          name: "list_tasks",
          summary: "Inspected project tasks",
          status: "success",
          args: `{ "project_id": "${activeProjectId}" }`,
          result: `{ "total": ${allTasks.length}, "pending": ${pendingCount}, "in_progress": ${inProgressCount}, "completed": ${completedCount} }`,
        },
      },
    ];
    setChatsByProject((prev) => ({
      ...prev,
      [activeProjectId]: [...(prev[activeProjectId] ?? []), ...nextMessages],
    }));
  }

  function handleResolveAction(index: number, decision: "confirm" | "reject") {
    const message = chat[index];
    const action = message?.pendingAction;
    if (!action || action.status !== "pending") return;

    setChatsByProject((prev) => ({
      ...prev,
      [activeProjectId]: (prev[activeProjectId] ?? []).map((msg, idx) =>
        idx === index && msg.pendingAction
          ? { ...msg, pendingAction: { ...msg.pendingAction, status: decision === "confirm" ? "executed" : "rejected" } }
          : msg,
      ),
    }));

    if (decision === "confirm") {
      if (action.targetTaskId) {
        setTasksByProject((prev) => ({
          ...prev,
          [activeProjectId]: (prev[activeProjectId] ?? []).filter(
            (t) => t.id !== action.targetTaskId,
          ),
        }));
      }
      showToast("Action confirmed and task deleted.");
    } else {
      showToast("Action rejected. No changes made.", "info");
    }
  }

  // Live countdown for pending confirmation (local UI preview only)
  useEffect(() => {
    const interval = setInterval(() => {
      setChatsByProject((prev) => {
        const list = prev[activeProjectId];
        if (!list || !list.some((m) => m.pendingAction?.status === "pending")) {
          return prev;
        }
        return {
          ...prev,
          [activeProjectId]: list.map((m) =>
            m.pendingAction && m.pendingAction.status === "pending" && m.pendingAction.secondsLeft > 0
              ? { ...m, pendingAction: { ...m.pendingAction, secondsLeft: m.pendingAction.secondsLeft - 1 } }
              : m,
          ),
        };
      });
    }, 1000);
    return () => clearInterval(interval);
  }, [activeProjectId]);

  // Assistant panel drag-resize (desktop only)
  useEffect(() => {
    if (!resizing) return;
    function onMove(e: MouseEvent) {
      const root = getComputedStyle(document.documentElement);
      const min = parseFloat(root.getPropertyValue("--ds-layout-assistant-min"));
      const max = parseFloat(root.getPropertyValue("--ds-layout-assistant-max"));
      setAssistantWidth(Math.min(max, Math.max(min, window.innerWidth - e.clientX)));
    }
    function onUp() {
      setResizing(false);
    }
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
  }, [resizing]);

  const assistantNode = (className?: string, style?: React.CSSProperties, handle?: React.ReactNode) => (
    <AssistantPanel
      projectName={activeProject?.name ?? ""}
      messages={chat}
      onSend={handleSendMessage}
      onClear={() => {
        setChatsByProject((prev) => ({ ...prev, [activeProjectId]: [] }));
      }}
      onClose={() => setAssistantOpen(false)}
      onConfirmAction={(idx) => handleResolveAction(idx, "confirm")}
      onRejectAction={(idx) => handleResolveAction(idx, "reject")}
      className={className}
      style={style}
      resizeHandle={handle}
    />
  );

  return (
    <div className="min-h-screen flex bg-surface-app">
      {/* Projects loading / error banner */}
      {projectsLoading ? (
        <div className="absolute inset-0 z-50 flex items-center justify-center bg-surface">
          <div className="flex flex-col items-center gap-pm-sm text-on-surface">
            <p className="text-body">Loading projects…</p>
          </div>
        </div>
      ) : projectsError ? (
        <div className="absolute inset-0 z-50 flex items-center justify-center p-pm-lg bg-surface text-on-surface text-center">
          <div className="flex flex-col items-center gap-pm-md max-w-sm">
            <p className="text-body">{projectsError.message}</p>
            <Button variant="ghost" onClick={retryProjects}>Retry</Button>
          </div>
        </div>
      ) : projects.length === 0 ? (
        <div className="absolute inset-0 z-50 flex flex-col items-center justify-center bg-surface text-on-surface text-center p-pm-lg">
          <p className="text-body">No projects yet.</p>
          <Button variant="primary" onClick={() => {
            setEditingProjectId(null);
            setProjectModalOpen(true);
          }}>New project</Button>
        </div>
      ) : null}

      {/* Desktop / tablet sidebar */}
      <ProjectSidebar
        projects={projects}
        activeProjectId={activeProjectId}
        collapsed={sidebarCollapsed}
        onCollapse={() => setSidebarCollapsed(true)}
        onExpand={() => setSidebarCollapsed(false)}
        onSelectProject={handleSelectProject}
        onNewProject={() => {
          setEditingProjectId(null);
          setProjectModalOpen(true);
        }}
      />

      {/* Center workspace */}
      <main className="flex-1 min-w-0 min-h-screen bg-surface flex flex-col">
        {/* Mobile header + segmented switcher */}
        <div className="lg:hidden border-b border-outline">
          <div className="px-pm-md py-pm-sm flex items-center justify-between gap-pm-sm">
            <div className="flex items-center gap-pm-sm min-w-0">
              <div className="w-7 h-7 rounded-default bg-primary text-on-primary flex items-center justify-center shrink-0">
                <Icon name="check" size={16} />
              </div>
              <span className="text-title-md text-on-surface truncate">
                {activeProject?.name}
              </span>
            </div>
            <Button
              variant="ghost"
              size="icon"
              icon="plus"
              aria-label="New project"
              onClick={() => {
                setEditingProjectId(null);
                setProjectModalOpen(true);
              }}
            />
          </div>
          <div className="px-pm-md pb-pm-sm grid grid-cols-2 gap-pm-xs bg-surface-secondary p-pm-xs">
            {(["tasks", "chat"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setMobileTab(tab)}
                className={`h-8 rounded-sm text-label-md transition-colors duration-state-change ${
                  mobileTab === tab
                    ? "bg-surface text-on-surface shadow-subtle"
                    : "text-on-surface-subtle"
                }`}
              >
                {tab === "tasks" ? "Tasks" : "AI Chat"}
              </button>
            ))}
          </div>
        </div>

        {/* Desktop project header */}
        {activeProject && (
          <div className="hidden lg:block">
            <ProjectHeader
              project={activeProject}
              onEdit={() => {
                setEditingProjectId(activeProject.id);
                setProjectModalOpen(true);
              }}
              onDelete={() => setDeleteProjectName(activeProject.name)}
              onToggleAssistant={() => setAssistantOpen((prev) => !prev)}
            />
          </div>
        )}

        <div className={mobileTab === "tasks" ? "flex-1 flex flex-col" : "hidden lg:flex lg:flex-1 lg:flex-col"}>
          <ProjectStatsBar tasks={tasks} />
          <TaskToolbar
            filter={filter}
            viewMode={viewMode}
            onFilterChange={(next) => {
              setFilter(next);
              setPage(1);
            }}
            onViewModeChange={setViewMode}
            onNewTask={() => {
              setEditingTaskId(null);
              setTaskModalOpen(true);
            }}
          />

          <div className="flex-1 p-pm-lg overflow-y-auto">
            {tasksLoading ? (
              <div className="flex flex-col items-center justify-center h-full text-on-surface-subtle">
                <p className="text-body">Loading tasks…</p>
              </div>
            ) : tasksError ? (
              <div className="flex flex-col items-center justify-center h-full gap-pm-md text-center p-pm-lg">
                <p className="text-body">{tasksError.message}</p>
                <Button variant="ghost" onClick={retryTasks}>Retry</Button>
              </div>
            ) : viewMode === "list" ? (
              <TaskListView
                tasks={pageTasks}
                onOpenTask={(task) => setSelectedTaskId(task.id)}
                onEditTask={(task) => {
                  setEditingTaskId(task.id);
                  setTaskModalOpen(true);
                }}
              />
            ) : (
              <TaskBoardView
                tasks={filteredTasks}
                onOpenTask={(task) => setSelectedTaskId(task.id)}
              />
            )}
          </div>

          <footer className="px-pm-lg py-pm-md border-t border-outline flex items-center justify-between gap-pm-md bg-surface">
            <Pagination
              start={filteredTasks.length ? start + 1 : 0}
              end={Math.min(start + PAGE_SIZE, filteredTasks.length)}
              total={filteredTasks.length}
              page={safePage}
              totalPages={totalPages}
              onPrev={() => setPage((p) => Math.max(1, p - 1))}
              onNext={() => setPage((p) => Math.min(totalPages, p + 1))}
            />
          </footer>
        </div>
      </main>

      {/* Desktop assistant + resize handle */}
      {assistantOpen &&
        assistantNode(
          "hidden lg:flex shrink-0 min-h-screen bg-surface flex-col",
          assistantWidth ? { width: `${assistantWidth}px` } : undefined,
          <div
            title="Drag to resize AI Assistant"
            onMouseDown={() => setResizing(true)}
            className="hidden lg:block w-1 bg-outline hover:bg-primary cursor-col-resize shrink-0 transition-colors duration-state-change ease-state-change"
          />,
        )}

      {/* Mobile assistant pane */}
      {mobileTab === "chat" &&
        assistantNode("flex lg:hidden w-full min-h-screen bg-surface flex-col")}

      <TaskDetailsDrawer
        task={selectedTask}
        onClose={() => setSelectedTaskId(null)}
        onEdit={() => {
          setEditingTaskId(selectedTaskId);
          setSelectedTaskId(null);
          setTaskModalOpen(true);
        }}
        onDelete={handleDeleteSelectedTask}
      />

      <TaskFormModal
        open={taskModalOpen}
        task={editingTask}
        onClose={() => {
          setTaskModalOpen(false);
          setEditingTaskId(null);
        }}
        onSubmit={handleTaskSubmit}
      />

      <ProjectFormModal
        open={projectModalOpen}
        project={editingProject}
        onClose={() => {
          setProjectModalOpen(false);
          setEditingProjectId(null);
        }}
        onSubmit={handleProjectSubmit}
      />

      <DeleteProjectDialog
        projectName={deleteProjectName}
        onClose={() => setDeleteProjectName(null)}
        onConfirm={handleConfirmDeleteProject}
      />

      <ToastContainer toasts={toasts} />
    </div>
  );
}
