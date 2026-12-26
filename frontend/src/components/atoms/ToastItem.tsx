import { Icon, type IconName } from "./Icon";

export type ToastType = "success" | "error" | "warning" | "info";

const TOAST_META: Record<ToastType, { wrapper: string; icon: IconName; iconClass: string }> = {
  success: {
    wrapper: "bg-surface border-success-border text-on-surface",
    icon: "check_circle",
    iconClass: "text-success",
  },
  error: {
    wrapper: "bg-destructive-container border-destructive-border text-on-destructive-container",
    icon: "error",
    iconClass: "text-destructive",
  },
  warning: {
    wrapper: "bg-warning-container border-warning-border text-on-warning-container",
    icon: "warning",
    iconClass: "text-warning",
  },
  info: {
    wrapper: "bg-info-container border-info-border text-on-info-container",
    icon: "info",
    iconClass: "text-info",
  },
};

export function ToastItem({ message, type = "success" }: { message: string; type?: ToastType }) {
  const meta = TOAST_META[type];
  return (
    <div
      role="status"
      className={`pointer-events-auto flex items-center gap-pm-sm px-pm-md py-pm-sm rounded-md border shadow-floating ${meta.wrapper}`}
    >
      <Icon name={meta.icon} size={18} className={meta.iconClass} />
      <span className="text-label-md">{message}</span>
    </div>
  );
}
