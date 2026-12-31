import { Icon } from "@/components/atoms/Icon";
import { Button } from "@/components/atoms/Button";
import { Mono, TitleMd } from "@/styles/Typography";
import type { PendingAction } from "@/types";

export function formatTimer(sec: number): string {
  const minutes = String(Math.floor(sec / 60)).padStart(2, "0");
  const seconds = String(sec % 60).padStart(2, "0");
  return `${minutes}:${seconds}`;
}

interface ConfirmationCardProps {
  action: PendingAction;
  timerId?: string;
  onConfirm: () => void;
  onReject: () => void;
}

const isResolved = (status: PendingAction["status"]) =>
  status === "executed" || status === "rejected" || status === "expired" || status === "failed";

export function ConfirmationCard({
  action,
  timerId,
  onConfirm,
  onReject,
}: ConfirmationCardProps) {
  const disabled = isResolved(action.status);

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

  if (action.status === "expired") {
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
              Confirmation Expired
            </p>
            <TitleMd as="h4" className="text-on-surface mt-pm-xs">
              {action.title}
            </TitleMd>
          </div>
        </div>
        <p className="text-body-sm text-on-surface-subtle">
          The action window closed before you confirmed. Please retry your request.
        </p>
        {action.error && (
          <p className="text-body-sm text-destructive">{action.error}</p>
        )}
      </div>
    );
  }

  if (action.status === "failed") {
    return (
      <div className="rounded-lg bg-destructive-container border border-destructive-border p-pm-md flex flex-col gap-pm-sm">
        <div className="flex items-start gap-pm-sm">
          <Icon
            name="error"
            size={20}
            className="text-destructive mt-0.5"
          />
          <div>
            <p className="text-label-sm uppercase tracking-wider text-destructive">
              Action Failed
            </p>
            <TitleMd as="h4" className="text-on-surface mt-pm-xs">
              {action.title}
            </TitleMd>
          </div>
        </div>
        <p className="text-body-sm text-on-surface-subtle">
          The confirmed action could not be completed.
        </p>
        {action.error && (
          <p className="text-body-sm text-on-surface-subtle">{action.error}</p>
        )}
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
      {action.error && (
        <p className="text-body-sm text-destructive">{action.error}</p>
      )}
      <div className="flex items-center justify-end gap-pm-sm pt-pm-xs">
        <Button
          variant="secondary"
          size="compact"
          label="Cancel"
          labelClassName="text-label-md"
          onClick={onReject}
          disabled={disabled}
        />
        <Button
          variant="destructive"
          size="compact"
          label="Confirm Action"
          labelClassName="text-label-md"
          onClick={onConfirm}
          disabled={disabled}
        />
      </div>
    </div>
  );
}
