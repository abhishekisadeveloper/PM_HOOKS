import { Button } from "@/components/atoms/Button";
import { Avatar } from "@/components/atoms/Avatar";
import { BrandHeader } from "@/components/molecules/BrandHeader";
import { ProjectNavItem } from "@/components/molecules/ProjectNavItem";
import { SidebarNavLink } from "@/components/molecules/SidebarNavLink";
import type { DemoProject } from "@/lib/placeholders";

interface ProjectSidebarProps {
  projects: DemoProject[];
  activeProjectId: string;
  collapsed: boolean;
  onCollapse: () => void;
  onExpand: () => void;
  onSelectProject: (id: string) => void;
  onNewProject: () => void;
}

const VIEW_LINKS = [
  { icon: "folder_open" as const, label: "Projects Overview" },
  { icon: "history" as const, label: "Session Activity" },
  { icon: "bell" as const, label: "System States" },
];

export function ProjectSidebar({
  projects,
  activeProjectId,
  collapsed,
  onCollapse,
  onExpand,
  onSelectProject,
  onNewProject,
}: ProjectSidebarProps) {
  if (collapsed) {
    return (
      <div className="w-[var(--ds-layout-sidebar-rail)] shrink-0 min-h-screen bg-surface border-r border-outline flex flex-col items-center py-pm-md gap-pm-md">
        <Button
          variant="ghost"
          size="icon"
          icon="panel_left_open"
          iconSize={20}
          aria-label="Expand sidebar"
          title="Expand sidebar"
          onClick={onExpand}
          className="w-9 h-9"
        />
        <Button
          variant="primary"
          size="icon"
          icon="plus"
          aria-label="New project"
          title="New project"
          onClick={onNewProject}
          className="w-9 h-9"
        />
      </div>
    );
  }

  return (
    <aside className="hidden lg:flex w-[var(--ds-layout-sidebar)] shrink-0 min-h-screen bg-surface border-r border-outline flex-col justify-between transition-all duration-surface-enter ease-enter">
      <div className="flex flex-col gap-pm-md p-pm-md">
        <BrandHeader onCollapse={onCollapse} />

        <Button
          icon="plus"
          iconSize={18}
          label="New Project"
          labelClassName="text-label-lg"
          onClick={onNewProject}
          className="w-full h-10"
        />

        <div className="flex flex-col gap-pm-xs pt-pm-xs">
          <div className="flex items-center justify-between px-pm-sm">
            <span className="text-label-sm uppercase tracking-wider text-on-surface-variant">
              Projects
            </span>
            <span className="text-label-sm text-on-surface hover:underline cursor-default">
              All
            </span>
          </div>
          <nav aria-label="Projects" className="flex flex-col gap-pm-xs">
            {projects.map((project) => (
              <ProjectNavItem
                key={project.id}
                project={project}
                active={project.id === activeProjectId}
                onSelect={() => onSelectProject(project.id)}
              />
            ))}
          </nav>
        </div>

        <div className="flex flex-col gap-pm-xs pt-pm-md border-t border-outline">
          <span className="px-pm-sm text-label-sm uppercase tracking-wider text-on-surface-variant">
            Views
          </span>
          {VIEW_LINKS.map((link) => (
            <SidebarNavLink key={link.label} icon={link.icon} label={link.label} />
          ))}
        </div>
      </div>

      {/* Dummy profile & settings entry (roulbook.md §5) */}
      <div className="p-pm-md border-t border-outline flex flex-col gap-pm-xs">
        <SidebarNavLink icon="settings" label="Settings" />
        <div className="flex items-center gap-pm-sm px-pm-sm py-pm-xs">
          <Avatar initials="AR" />
          <div className="min-w-0 flex-1">
            <p className="text-label-md text-on-surface truncate">Alex Rivera</p>
            <p className="text-label-sm text-on-surface-variant truncate">
              Engineering Lead
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}
