export function Avatar({ initials }: { initials: string }) {
  return (
    <div className="w-7 h-7 rounded-full bg-primary text-on-primary flex items-center justify-center shrink-0 text-label-sm font-medium">
      {initials}
    </div>
  );
}
