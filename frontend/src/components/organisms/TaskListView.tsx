import { Icon } from "@/components/atoms/Icon";
import { TaskRow } from "@/components/molecules/TaskRow";
import { TitleMd, BodySm } from "@/styles/Typography";
import type { DemoTask } from "@/lib/placeholders";

interface TaskListViewProps {
  tasks: DemoTask[];
  onOpenTask: (task: DemoTask) => void;
  onEditTask: (task: DemoTask) => void;
}

export function TaskListView({ tasks, onOpenTask, onEditTask }: TaskListViewProps) {
  return (
    <div className="border border-outline rounded-md overflow-hidden bg-surface">
      <div className="grid grid-cols-12 gap-pm-md px-pm-md py-pm-sm bg-surface-app border-b border-outline text-on-surface-variant text-label-sm uppercase tracking-wider">
        <div className="col-span-6">Task</div>
        <div className="col-span-2">Status</div>
        <div className="col-span-2">Due Date</div>
        <div className="col-span-2 text-right">Actions</div>
      </div>
      <div className="divide-y divide-outline">
        {tasks.length === 0 ? (
          <div className="p-pm-xl text-center flex flex-col items-center gap-pm-sm">
            <Icon name="checklist" size={32} className="text-on-surface-muted" />
            <TitleMd className="text-on-surface">No tasks found</TitleMd>
            <BodySm className="text-on-surface-variant">
              Create a new task or ask the AI Assistant to add one.
            </BodySm>
          </div>
        ) : (
          tasks.map((task) => (
            <TaskRow
              key={task.id}
              task={task}
              onOpen={() => onOpenTask(task)}
              onEdit={() => onEditTask(task)}
            />
          ))
        )}
      </div>
    </div>
  );
}
