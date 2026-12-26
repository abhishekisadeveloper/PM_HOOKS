import { Icon, type IconName } from "@/components/atoms/Icon";

interface SidebarNavLinkProps {
  icon: IconName;
  label: string;
  onClick?: () => void;
}

/* Non-navigating placeholder for secondary views not yet provided as screens. */
export function SidebarNavLink({ icon, label, onClick }: SidebarNavLinkProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="flex items-center gap-pm-sm px-pm-sm h-[var(--ds-control-nav)] rounded-default text-body-sm text-on-surface-subtle hover:bg-surface-hover hover:text-on-surface transition-colors duration-state-change ease-state-change w-full text-left"
    >
      <Icon name={icon} size={18} />
      <span>{label}</span>
    </button>
  );
}
