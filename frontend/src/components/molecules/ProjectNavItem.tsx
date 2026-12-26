import { Icon } from "@/components/atoms/Icon";
import type { DemoProject } from "@/lib/placeholders";

interface ProjectNavItemProps {
  project: DemoProject;
  active: boolean;
  onSelect: () => void;
}

export function ProjectNavItem({ project, active, onSelect }: ProjectNavItemProps) {
  return (
    <button
      type="button"
      onClick={onSelect}
      className={`group w-full flex items-center justify-between gap-pm-sm px-pm-sm h-[var(--ds-control-nav)] rounded-default text-left transition-colors duration-state-change ease-state-change ${
        active
          ? "bg-surface-secondary text-on-surface font-medium"
          : "text-on-surface-subtle hover:bg-surface-hover hover:text-on-surface"
      }`}
    >
      <span className="flex items-center gap-pm-sm min-w-0">
        <span className={`w-2 h-2 rounded-full ${project.dotClass} shrink-0`} />
        <span className="truncate text-body-sm">{project.name}</span>
      </span>
      {/* Static decorative action — no menu in UI-only phase */}
      <Icon
        name="more_horizontal"
        size={16}
        className="opacity-0 group-hover:opacity-100 text-on-surface-variant"
      />
    </button>
  );
}
