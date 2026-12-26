import type { ReactNode } from "react";
import type { TaskStatus } from "@/lib/placeholders";

const STATUS_META: Record<
  TaskStatus,
  { label: string; wrapper: string; dot: string }
> = {
  completed: {
    label: "Completed",
    wrapper: "bg-success-container text-on-success-container border-success-border",
    dot: "bg-success",
  },
  in_progress: {
    label: "In Progress",
    wrapper: "bg-info-container text-on-info-container border-info-border",
    dot: "bg-info",
  },
  pending: {
    label: "Pending",
    wrapper: "bg-surface-secondary text-on-surface-subtle border-outline",
    dot: "bg-on-surface-variant",
  },
};

export function StatusBadge({ status }: { status: TaskStatus }) {
  const meta = STATUS_META[status];
  return (
    <span
      className={`inline-flex items-center gap-pm-xs px-pm-sm py-0.5 rounded-full border text-label-sm ${meta.wrapper}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${meta.dot}`} />
      {meta.label}
    </span>
  );
}

export function CounterBadge({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`px-pm-sm py-0.5 rounded-full bg-surface text-on-surface-subtle border border-outline text-label-sm pm-tabular ${className}`}
    >
      {children}
    </span>
  );
}

export function ActiveProjectBadge() {
  return (
    <span className="inline-flex items-center gap-pm-xs px-pm-sm py-0.5 rounded-full bg-surface-secondary border border-outline text-on-surface text-label-sm">
      <span className="w-1.5 h-1.5 rounded-full bg-primary" />
      Active Project
    </span>
  );
}
