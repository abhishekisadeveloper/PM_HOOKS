import { Button } from "@/components/atoms/Button";
import { ActiveProjectBadge } from "@/components/atoms/Badge";
import { Icon, type IconName } from "@/components/atoms/Icon";
import { H2, BodySm } from "@/styles/Typography";
import type { DemoProject } from "@/lib/placeholders";

interface ProjectHeaderProps {
  project: DemoProject;
  onEdit: () => void;
  onDelete: () => void;
  onToggleAssistant: () => void;
}

export function ProjectHeader({
  project,
  onEdit,
  onDelete,
  onToggleAssistant,
}: ProjectHeaderProps) {
  return (
    <header className="px-pm-lg py-pm-md border-b border-outline flex flex-wrap items-start justify-between gap-pm-md">
      <div className="flex items-start gap-pm-md min-w-0">
        <div className="w-10 h-10 rounded-md bg-surface-secondary border border-outline text-on-surface flex items-center justify-center shrink-0 mt-0.5">
          <Icon name={(project.icon as IconName) || "folder"} size={20} />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-pm-sm flex-wrap">
            <H2 className="text-on-surface">{project.name}</H2>
            <ActiveProjectBadge />
          </div>
          <BodySm className="text-on-surface-variant mt-pm-xs max-w-2xl">
            {project.description || "No project description provided."}
          </BodySm>
        </div>
      </div>

      <div className="flex items-center gap-pm-sm shrink-0">
        <Button
          variant="secondary"
          icon="edit"
          iconSize={16}
          label="Edit Project"
          labelClassName="text-label-md"
          onClick={onEdit}
        />
        <Button
          variant="secondary"
          icon="trash"
          iconSize={16}
          label="Delete"
          labelClassName="text-label-md"
          className="text-on-destructive-container hover:bg-destructive-container hover:border-destructive-border"
          aria-label="Delete project"
          onClick={onDelete}
        />
        <Button
          variant="subtle"
          icon="sparkles"
          iconSize={18}
          label="AI Assistant"
          labelClassName="text-label-md"
          aria-label="Toggle AI Assistant"
          title="Toggle AI Assistant"
          onClick={onToggleAssistant}
        />
      </div>
    </header>
  );
}
