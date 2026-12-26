import type { ReactNode } from "react";
import { Label } from "@/styles/Typography";

interface FormFieldProps {
  label: string;
  required?: boolean;
  error?: string;
  children: ReactNode;
}

export function FormField({ label, required = false, error, children }: FormFieldProps) {
  return (
    <label className="flex flex-col gap-pm-xs">
      <Label as="span" className="text-on-surface">
        {label} {required && <span className="text-destructive">*</span>}
      </Label>
      {children}
      {error && (
        <span role="alert" className="text-label-sm text-destructive">
          {error}
        </span>
      )}
    </label>
  );
}
