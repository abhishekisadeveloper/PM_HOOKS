import { Button } from "@/components/atoms/Button";
import { Icon } from "@/components/atoms/Icon";
import { StatusBadge } from "@/components/atoms/Badge";
import { TaskDetailField } from "@/components/molecules/TaskDetailField";
import { H2 } from "@/styles/Typography";
import type { DemoTask } from "@/lib/placeholders";

interface TaskDetailsDrawerProps {
  task: DemoTask | null;
  onClose: () => void;
  onEdit: () => void;
  onDelete: () => void;
}

export function TaskDetailsDrawer({
  task,
  onClose,
  onEdit,
  onDelete,
}: TaskDetailsDrawerProps) {
  if (!task) return null;

  return (
    <div
      className="fixed inset-0 z-40 bg-on-surface/25 flex justify-end"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="drawer-task-title"
        className="w-full max-w-md min-h-screen bg-surface border-l border-outline flex flex-col justify-between shadow-floating"
      >
        <div>
          <header className="px-pm-lg py-pm-md border-b border-outline flex items-center justify-between gap-pm-md">
            <span className="text-label-md uppercase tracking-wider text-on-surface-variant">
              Task Details
            </span>
            <Button
              variant="ghost"
              size="icon"
              icon="close"
              iconSize={20}
              aria-label="Close details"
              onClick={onClose}
            />
          </header>
          <div className="p-pm-lg flex flex-col gap-pm-lg">
            <div className="flex flex-col gap-pm-sm">
              <div>
                <StatusBadge status={task.status} />
              </div>
              <H2 id="drawer-task-title" className="text-on-surface">
                {task.title}
              </H2>
            </div>

            <div className="flex flex-col gap-pm-xs">
              <span className="text-label-md text-on-surface-variant">
                Description
              </span>
              <p className="text-body-md text-on-surface leading-relaxed">
                {task.description || "No description added."}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-pm-md pt-pm-md border-t border-outline">
              <TaskDetailField label="Due Date" tabular>
                {task.dueDate || "Not set"}
              </TaskDetailField>
              <TaskDetailField label="Created" tabular>
                {task.createdAt || "—"}
              </TaskDetailField>
            </div>
          </div>
        </div>

        <footer className="px-pm-lg py-pm-md border-t border-outline bg-surface-app flex items-center justify-between gap-pm-sm">
          <Button
            variant="secondary"
            icon="trash"
            iconSize={18}
            label="Delete"
            labelClassName="text-label-lg"
            className="text-on-destructive-container border-destructive-border hover:bg-destructive-container"
            onClick={onDelete}
          />
          <Button
            variant="primary"
            icon="edit"
            iconSize={18}
            label="Edit Task"
            labelClassName="text-label-lg"
            onClick={onEdit}
          />
        </footer>
      </aside>
    </div>
  );
}
