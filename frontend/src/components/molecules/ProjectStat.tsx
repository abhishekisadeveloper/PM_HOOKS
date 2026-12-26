import { TitleLg } from "@/styles/Typography";

interface ProjectStatProps {
  label: string;
  value: number | string;
}

export function ProjectStat({ label, value }: ProjectStatProps) {
  return (
    <div className="flex items-center gap-pm-sm">
      <span className="text-label-md text-on-surface-variant">{label}</span>
      <TitleLg as="span" className="text-on-surface pm-tabular">
        {value}
      </TitleLg>
    </div>
  );
}
