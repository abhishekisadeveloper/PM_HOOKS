import { Button } from "@/components/atoms/Button";
import { Icon } from "@/components/atoms/Icon";
import { TitleMd } from "@/styles/Typography";

interface BrandHeaderProps {
  onCollapse: () => void;
}

export function BrandHeader({ onCollapse }: BrandHeaderProps) {
  return (
    <div className="flex items-center justify-between px-pm-xs">
      <div className="flex items-center gap-pm-sm">
        <div className="w-7 h-7 rounded-default bg-primary text-on-primary flex items-center justify-center shrink-0">
          <Icon name="check" size={16} />
        </div>
        <TitleMd as="span" className="text-on-surface tracking-tight">
          PM Hook
        </TitleMd>
      </div>
      <Button
        variant="ghost"
        size="icon"
        icon="panel_left_close"
        iconSize={18}
        aria-label="Collapse sidebar"
        title="Collapse sidebar"
        onClick={onCollapse}
      />
    </div>
  );
}
