import { useEffect, useRef } from "react";
import { Button } from "@/components/atoms/Button";
import { Icon } from "@/components/atoms/Icon";
import { TitleLg, BodySm } from "@/styles/Typography";

interface DeleteProjectDialogProps {
  projectName: string | null;
  onClose: () => void;
  onConfirm: () => void;
}

export function DeleteProjectDialog({
  projectName,
  onClose,
  onConfirm,
}: DeleteProjectDialogProps) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (projectName) {
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [projectName]);

  return (
    <dialog
      ref={ref}
      role="alertdialog"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="m-auto w-full max-w-md rounded-xl bg-surface border border-outline p-0 shadow-floating backdrop:bg-on-surface/40"
    >
      <div className="p-pm-lg flex items-start gap-pm-md">
        <div className="w-10 h-10 rounded-full bg-destructive-container flex items-center justify-center shrink-0">
          <Icon name="delete_forever" size={22} className="text-destructive" />
        </div>
        <div>
          <TitleLg className="text-on-surface">
            Delete {projectName}?
          </TitleLg>
          <BodySm className="text-on-surface-variant mt-pm-xs">
            Deleting this project permanently removes all associated tasks and
            pending AI confirmation actions. This cannot be undone.
          </BodySm>
        </div>
      </div>
      <footer className="px-pm-lg py-pm-md border-t border-outline bg-surface-app flex items-center justify-end gap-pm-sm">
        <Button
          variant="secondary"
          label="Cancel"
          labelClassName="text-label-lg"
          onClick={onClose}
        />
        <Button
          variant="destructive"
          label="Delete Project"
          labelClassName="text-label-lg"
          onClick={onConfirm}
        />
      </footer>
    </dialog>
  );
}
