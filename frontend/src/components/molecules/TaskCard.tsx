import { StatusBadge } from "@/components/atoms/Badge";
import type { Task } from "@/types";

interface TaskCardProps {
  task: Task;
  onOpen: () => void;
}

export function TaskCard({ task, onOpen }: TaskCardProps) {
  return (
    <div
      role="button"
      tabIndex={0}
      onClick={onOpen}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onOpen();
        }
      }}
      className="bg-surface border border-outline hover:border-outline-strong rounded-default p-pm-md flex flex-col gap-pm-xs cursor-pointer transition-colors duration-state-change ease-state-change"
    >
      <p className="font-label text-label-lg text-on-surface">{task.title}</p>
      {task.description && (
        <p className="text-body-sm text-on-surface-variant line-clamp-2">
          {task.description}
        </p>
      )}
      <div className="flex items-center justify-between pt-pm-xs">
        <span className="text-label-sm text-on-surface-variant pm-tabular">
          {task.dueDate ? `Due ${task.dueDate}` : "No due date"}
        </span>
        <StatusBadge status={task.status} />
      </div>
    </div>
  );
}
