import { ProjectStat } from "@/components/molecules/ProjectStat";
import { ProgressBar } from "@/components/atoms/ProgressBar";
import type { DemoTask } from "@/lib/placeholders";

interface ProjectStatsBarProps {
  tasks: DemoTask[];
}

export function ProjectStatsBar({ tasks }: ProjectStatsBarProps) {
  const total = tasks.length;
  const inProgress = tasks.filter((t) => t.status === "in_progress").length;
  const completed = tasks.filter((t) => t.status === "completed").length;
  const pct = total ? Math.round((completed / total) * 100) : 0;

  return (
    <section
      aria-label="Task summary"
      className="px-pm-lg py-pm-md bg-surface-app border-b border-outline flex flex-wrap items-center justify-between gap-pm-md"
    >
      <div className="flex items-center gap-pm-lg flex-wrap">
        <ProjectStat label="Total Tasks" value={total} />
        <div className="w-px h-4 bg-outline" />
        <ProjectStat label="In Progress" value={inProgress} />
        <div className="w-px h-4 bg-outline" />
        <ProjectStat label="Completed" value={completed} />
      </div>

      <div className="flex items-center gap-pm-sm min-w-[var(--ds-layout-progress-min)]">
        <ProgressBar percent={pct} />
        <span className="text-label-md text-on-surface-subtle pm-tabular">
          {pct}%
        </span>
      </div>
    </section>
  );
}
