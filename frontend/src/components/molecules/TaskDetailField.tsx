import type { ReactNode } from "react";

interface TaskDetailFieldProps {
  label: string;
  children: ReactNode;
  tabular?: boolean;
}

export function TaskDetailField({ label, children, tabular = false }: TaskDetailFieldProps) {
  return (
    <div className="flex flex-col gap-pm-xs">
      <span className="text-label-sm text-on-surface-variant">{label}</span>
      <span className={`text-body-sm text-on-surface ${tabular ? "pm-tabular" : ""}`}>
        {children}
      </span>
    </div>
  );
}
