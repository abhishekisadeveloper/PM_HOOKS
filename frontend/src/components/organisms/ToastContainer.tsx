import { ToastItem, type ToastType } from "@/components/atoms/ToastItem";
import type { DemoToast } from "@/lib/placeholders";

interface ToastContainerProps {
  toasts: DemoToast[];
}

export function ToastContainer({ toasts }: ToastContainerProps) {
  return (
    <div
      aria-live="polite"
      className="fixed bottom-md right-md z-50 flex flex-col gap-pm-sm pointer-events-none"
    >
      {toasts.map((toast) => (
        <ToastItem key={toast.id} message={toast.message} type={toast.type as ToastType} />
      ))}
    </div>
  );
}
