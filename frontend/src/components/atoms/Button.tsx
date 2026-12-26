import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Icon, type IconName } from "./Icon";

type ButtonVariant = "primary" | "secondary" | "destructive" | "ghost" | "subtle";
type ButtonSize = "default" | "compact" | "icon";

const VARIANT_CLASS: Record<ButtonVariant, string> = {
  primary: "bg-primary text-on-primary hover:bg-primary-hover",
  secondary: "bg-surface text-on-surface border border-outline-strong hover:bg-surface-hover",
  destructive: "bg-destructive text-on-destructive hover:bg-destructive-hover",
  ghost: "bg-transparent text-on-surface-subtle hover:bg-surface-hover hover:text-on-surface",
  subtle: "bg-surface-secondary text-on-surface border border-outline-strong hover:bg-surface-hover",
};

const SIZE_CLASS: Record<ButtonSize, string> = {
  default: "min-h-[var(--ds-control-button)] px-pm-md text-label-lg",
  compact: "h-8 px-pm-md text-label-md",
  icon: "w-8 h-8",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: IconName;
  iconSize?: number;
  iconAfter?: boolean;
  label?: ReactNode;
  labelClassName?: string;
}

export function Button({
  variant = "primary",
  size = "default",
  icon,
  iconSize = 18,
  iconAfter = false,
  label,
  labelClassName = "",
  className = "",
  children,
  type = "button",
  ...props
}: ButtonProps) {
  const content = (
    <>
      {icon && !iconAfter && <Icon name={icon} size={iconSize} />}
      {(label ?? children) && (
        <span className={labelClassName}>{label ?? children}</span>
      )}
      {icon && iconAfter && <Icon name={icon} size={iconSize} />}
    </>
  );

  return (
    <button
      type={type}
      className={`inline-flex items-center justify-center gap-pm-xs rounded-default transition-colors duration-state-change ease-state-change disabled:opacity-40 ${VARIANT_CLASS[variant]} ${SIZE_CLASS[size]} ${className}`}
      {...props}
    >
      {content}
    </button>
  );
}
