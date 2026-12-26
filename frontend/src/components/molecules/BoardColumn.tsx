import { CounterBadge } from "@/components/atoms/Badge";
import { TaskCard } from "./TaskCard";
import type { DemoTask, TaskStatus } from "@/lib/placeholders";

interface BoardColumnProps {
  status: TaskStatus;
  title: string;
  tasks: DemoTask[];
  onOpenTask: (task: DemoTask) => void;
}

export function BoardColumn({ status, title, tasks, onOpenTask }: BoardColumnProps) {
  return (
    <div className="bg-surface-app border border-outline rounded-md p-pm-md flex flex-col gap-pm-sm">
      <div className="flex items-center justify-between">
        <span className="text-label-lg text-on-surface">{title}</span>
        <CounterBadge>{tasks.length}</CounterBadge>
      </div>
      <div className="flex flex-col gap-pm-sm" data-status={status}>
        {tasks.map((task) => (
          <TaskCard key={task.id} task={task} onOpen={() => onOpenTask(task)} />
        ))}
      </div>
    </div>
  );
}
