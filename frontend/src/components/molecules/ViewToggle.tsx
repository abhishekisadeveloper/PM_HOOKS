import { Icon } from "@/components/atoms/Icon";

export type ViewMode = "list" | "board";

interface ViewToggleProps {
  value: ViewMode;
  onChange: (next: ViewMode) => void;
}

export function ViewToggle({ value, onChange }: ViewToggleProps) {
  return (
    <div className="flex items-center bg-surface-secondary p-pm-xs rounded-default border border-outline">
      <button
        type="button"
        aria-label="List view"
        onClick={() => onChange("list")}
        className={`inline-flex items-center gap-pm-xs px-pm-sm h-8 rounded-sm font-label text-label-md transition-colors duration-state-change ease-state-change ${
          value === "list"
            ? "bg-surface text-on-surface shadow-subtle"
            : "text-on-surface-subtle hover:text-on-surface"
        }`}
      >
        <Icon name="list" size={16} />
        <span>List</span>
      </button>
      <button
        type="button"
        aria-label="Board view"
        onClick={() => onChange("board")}
        className={`inline-flex items-center gap-pm-xs px-pm-sm h-8 rounded-sm font-label text-label-md transition-colors duration-state-change ease-state-change ${
          value === "board"
            ? "bg-surface text-on-surface shadow-subtle"
            : "text-on-surface-subtle hover:text-on-surface"
        }`}
      >
        <Icon name="kanban" size={16} />
        <span>Board</span>
      </button>
    </div>
  );
}
