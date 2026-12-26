import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/atoms/Button";
import { TextArea, TextInput } from "@/components/atoms/FormControls";
import { FormField } from "@/components/molecules/FormField";
import { TitleLg } from "@/styles/Typography";
import type { DemoProject } from "@/lib/placeholders";

export interface ProjectFormValue {
  name: string;
  description: string;
}

interface ProjectFormModalProps {
  open: boolean;
  project: DemoProject | null;
  onClose: () => void;
  onSubmit: (value: ProjectFormValue) => void;
}

export function ProjectFormModal({
  open,
  project,
  onClose,
  onSubmit,
}: ProjectFormModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open) {
      setName(project?.name ?? "");
      setDescription(project?.description ?? "");
      setError("");
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [open, project]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) {
      setError("Project name is required.");
      return;
    }
    onSubmit({ name: trimmed, description: description.trim() });
  }

  return (
    <dialog
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      className="m-auto w-full max-w-md rounded-xl bg-surface border border-outline p-0 shadow-floating backdrop:bg-on-surface/40"
    >
      <form onSubmit={handleSubmit} noValidate>
        <header className="px-pm-lg py-pm-md border-b border-outline flex items-center justify-between">
          <TitleLg className="text-on-surface">
            {project ? "Edit Project" : "Create New Project"}
          </TitleLg>
          <Button
            variant="ghost"
            size="icon"
            icon="close"
            iconSize={20}
            aria-label="Close"
            onClick={onClose}
          />
        </header>
        <div className="p-pm-lg flex flex-col gap-pm-md">
          <FormField label="Project Name" required error={error}>
            <TextInput
              value={name}
              onChange={(e) => {
                setName(e.target.value);
                if (error) setError("");
              }}
              placeholder="e.g., Website Redesign"
            />
          </FormField>
          <FormField label="Description">
            <TextArea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Brief summary of project goals..."
            />
          </FormField>
        </div>
        <footer className="px-pm-lg py-pm-md border-t border-outline bg-surface-app flex items-center justify-end gap-pm-sm">
          <Button
            variant="secondary"
            label="Cancel"
            labelClassName="text-label-lg"
            onClick={onClose}
          />
          <Button
            type="submit"
            variant="primary"
            label={project ? "Save Changes" : "Create Project"}
            labelClassName="text-label-lg"
          />
        </footer>
      </form>
    </dialog>
  );
}
