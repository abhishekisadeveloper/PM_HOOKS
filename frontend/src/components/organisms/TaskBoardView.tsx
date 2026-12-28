import { BoardColumn } from "@/components/molecules/BoardColumn";
import type { Task, TaskStatus } from "@/types";

interface TaskBoardViewProps {
  tasks: Task[];
  onOpenTask: (task: Task) => void;
}

const COLUMNS: { status: TaskStatus; title: string }[] = [
  { status: "pending", title: "Pending" },
  { status: "in_progress", title: "In Progress" },
  { status: "completed", title: "Completed" },
];

export function TaskBoardView({ tasks, onOpenTask }: TaskBoardViewProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-pm-md items-start">
      {COLUMNS.map((col) => (
        <BoardColumn
          key={col.status}
          status={col.status}
          title={col.title}
          tasks={tasks.filter((t) => t.status === col.status)}
          onOpenTask={onOpenTask}
        />
      ))}
    </div>
  );
}
