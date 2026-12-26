export function ProgressBar({ percent }: { percent: number }) {
  return (
    <div className="flex-1 h-2 rounded-full bg-outline overflow-hidden">
      <div
        className="h-full bg-primary rounded-full transition-all duration-surface-enter ease-enter"
        style={{ width: `${percent}%` }}
      />
    </div>
  );
}
