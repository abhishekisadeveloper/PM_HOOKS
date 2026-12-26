import { Button } from "@/components/atoms/Button";
import { FilterTabs, type TaskFilter } from "@/components/molecules/FilterTabs";
import { ViewToggle, type ViewMode } from "@/components/molecules/ViewToggle";

interface TaskToolbarProps {
  filter: TaskFilter;
  viewMode: ViewMode;
  onFilterChange: (next: TaskFilter) => void;
  onViewModeChange: (next: ViewMode) => void;
  onNewTask: () => void;
}

export function TaskToolbar({
  filter,
  viewMode,
  onFilterChange,
  onViewModeChange,
  onNewTask,
}: TaskToolbarProps) {
  return (
    <div className="px-pm-lg py-pm-md border-b border-outline flex flex-wrap items-center justify-between gap-pm-md">
      <FilterTabs value={filter} onChange={onFilterChange} />
      <div className="flex items-center gap-pm-sm">
        <ViewToggle value={viewMode} onChange={onViewModeChange} />
        <Button
          icon="plus"
          iconSize={18}
          label="New Task"
          labelClassName="text-label-lg"
          onClick={onNewTask}
          className="whitespace-nowrap shrink-0"
        />
      </div>
    </div>
  );
}
