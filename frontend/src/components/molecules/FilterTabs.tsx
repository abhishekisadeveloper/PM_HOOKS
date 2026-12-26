export type TaskFilter = "all" | "pending" | "in_progress" | "completed";

const TABS: { value: TaskFilter; label: string }[] = [
  { value: "all", label: "All Tasks" },
  { value: "pending", label: "Pending" },
  { value: "in_progress", label: "In Progress" },
  { value: "completed", label: "Completed" },
];

interface FilterTabsProps {
  value: TaskFilter;
  onChange: (next: TaskFilter) => void;
}

export function FilterTabs({ value, onChange }: FilterTabsProps) {
  return (
    <div
      role="tablist"
      aria-label="Task status filter"
      className="flex items-center gap-pm-xs bg-surface-secondary p-pm-xs rounded-default"
    >
      {TABS.map((tab) => {
        const active = value === tab.value;
        return (
          <button
            key={tab.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(tab.value)}
            className={`px-pm-md h-[var(--ds-control-tab)] rounded-sm font-label text-label-md transition-colors duration-state-change ease-state-change ${
              active
                ? "bg-surface text-on-surface shadow-subtle"
                : "text-on-surface-subtle hover:text-on-surface"
            }`}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}
