import { Button } from "@/components/atoms/Button";

interface PaginationProps {
  start: number;
  end: number;
  total: number;
  page: number;
  totalPages: number;
  onPrev: () => void;
  onNext: () => void;
}

export function Pagination({
  start,
  end,
  total,
  page,
  totalPages,
  onPrev,
  onNext,
}: PaginationProps) {
  return (
    <div className="flex items-center justify-between gap-pm-md">
      <p className="text-body-sm text-on-surface-variant pm-tabular">
        {total
          ? `Showing ${start}–${end} of ${total} tasks`
          : "No tasks match this filter"}
      </p>
      <div className="flex items-center gap-pm-sm">
        <Button
          variant="secondary"
          size="compact"
          icon="chevron_left"
          iconSize={16}
          label="Previous"
          labelClassName="text-label-md"
          disabled={page <= 1}
          onClick={onPrev}
        />
        <span className="text-label-md text-on-surface-subtle px-pm-sm pm-tabular">
          Page {page} of {totalPages}
        </span>
        <Button
          variant="secondary"
          size="compact"
          icon="chevron_right"
          iconSize={16}
          iconAfter
          label="Next"
          labelClassName="text-label-md"
          disabled={page >= totalPages}
          onClick={onNext}
        />
      </div>
    </div>
  );
}
