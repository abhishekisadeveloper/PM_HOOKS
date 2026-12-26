import { Icon } from "@/components/atoms/Icon";
import { Button } from "@/components/atoms/Button";
import { Mono, TitleMd } from "@/styles/Typography";
import type { DemoPendingAction } from "@/lib/placeholders";

export function formatTimer(sec: number): string {
  const minutes = String(Math.floor(sec / 60)).padStart(2, "0");
  const seconds = String(sec % 60).padStart(2, "0");
  return `${minutes}:${seconds}`;
}

interface ConfirmationCardProps {
  action: DemoPendingAction;
  timerId?: string;
  onConfirm: () => void;
  onReject: () => void;
}

export function ConfirmationCard({
  action,
  timerId,
  onConfirm,
  onReject,
}: ConfirmationCardProps) {
  if (action.status === "executed") {
    return (
      <div className="rounded-lg bg-success-container border border-success-border p-pm-md flex items-center gap-pm-sm">
        <Icon name="check_circle" size={20} className="text-success" />
        <div>
          <p className="text-label-md text-on-success-container">Action Executed</p>
          <p className="text-body-sm text-on-surface-subtle">
            {action.title} was confirmed and completed.
          </p>
        </div>
      </div>
    );
  }

  if (action.status === "rejected") {
    return (
      <div className="rounded-lg bg-surface-secondary border border-outline p-pm-md flex items-center gap-pm-sm">
        <Icon name="cancel" size={20} className="text-on-surface-variant" />
        <div>
          <p className="text-label-md text-on-surface">Action Rejected</p>
          <p className="text-body-sm text-on-surface-variant">
            Cancelled by user. No project data was modified.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-lg bg-warning-container border border-warning-border p-pm-md flex flex-col gap-pm-sm">
      <div className="flex items-start gap-pm-sm">
        <Icon
          name="warning"
          size={20}
          className="text-on-warning-container mt-0.5"
        />
        <div>
          <p className="text-label-sm uppercase tracking-wider text-on-warning-container">
            Confirmation Required
          </p>
          <TitleMd as="h4" className="text-on-surface mt-pm-xs">
            {action.title}
          </TitleMd>
        </div>
      </div>
      <p className="text-body-sm text-on-surface-subtle">{action.description}</p>
      <Mono tabular className="text-on-warning-container">
        Expires in <span id={timerId}>{formatTimer(action.secondsLeft)}</span>
      </Mono>
      <div className="flex items-center justify-end gap-pm-sm pt-pm-xs">
        <Button
          variant="secondary"
          size="compact"
          label="Cancel"
          labelClassName="text-label-md"
          onClick={onReject}
        />
        <Button
          variant="destructive"
          size="compact"
          label="Confirm Action"
          labelClassName="text-label-md"
          onClick={onConfirm}
        />
      </div>
    </div>
  );
}
