import { Icon } from "@/components/atoms/Icon";
import { StatusBadge } from "@/components/atoms/Badge";
import type { DemoTask } from "@/lib/placeholders";

interface TaskRowProps {
  task: DemoTask;
  onOpen: () => void;
  onEdit: () => void;
}

export function TaskRow({ task, onOpen, onEdit }: TaskRowProps) {
  const completed = task.status === "completed";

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
      className="grid grid-cols-12 gap-pm-md px-pm-md py-pm-md items-center hover:bg-surface-hover cursor-pointer transition-colors duration-state-change ease-state-change"
    >
      <div className="col-span-6 flex items-start gap-pm-sm min-w-0">
        <Icon
          name={completed ? "check_circle" : "circle"}
          size={18}
          className={`mt-0.5 ${completed ? "text-success" : "text-on-surface-variant"}`}
        />
        <div className="min-w-0">
          <p
            className={`font-label text-label-lg text-on-surface truncate ${
              completed ? "line-through text-on-surface-variant" : ""
            }`}
          >
            {task.title}
          </p>
          {task.description && (
            <p className="text-body-sm text-on-surface-variant truncate">
              {task.description}
            </p>
          )}
        </div>
      </div>
      <div className="col-span-2">
        <StatusBadge status={task.status} />
      </div>
      <div className="col-span-2 text-body-sm text-on-surface-subtle pm-tabular">
        {task.dueDate || "—"}
      </div>
      <div className="col-span-2 flex justify-end gap-pm-xs">
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onEdit();
          }}
          aria-label="Edit task"
          className="w-8 h-8 rounded-default flex items-center justify-center text-on-surface-variant hover:bg-surface hover:text-on-surface"
        >
          <Icon name="edit" size={18} />
        </button>
      </div>
    </div>
  );
}
