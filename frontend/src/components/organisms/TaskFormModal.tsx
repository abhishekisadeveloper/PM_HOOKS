import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/atoms/Button";
import { SelectInput, TextArea, TextInput } from "@/components/atoms/FormControls";
import { FormField } from "@/components/molecules/FormField";
import { TitleLg } from "@/styles/Typography";
import type { DemoTask, TaskStatus } from "@/lib/placeholders";

export interface TaskFormValue {
  title: string;
  description: string;
  status: TaskStatus;
  dueDate: string;
}

interface TaskFormModalProps {
  open: boolean;
  task: DemoTask | null;
  onClose: () => void;
  onSubmit: (value: TaskFormValue) => void;
}

export function TaskFormModal({ open, task, onClose, onSubmit }: TaskFormModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [status, setStatus] = useState<TaskStatus>("pending");
  const [dueDate, setDueDate] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open) {
      setTitle(task?.title ?? "");
      setDescription(task?.description ?? "");
      setStatus(task?.status ?? "pending");
      setDueDate(task?.dueDate ?? "");
      setError("");
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [open, task]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) {
      setError("Task title is required.");
      return;
    }
    onSubmit({ title: trimmed, description: description.trim(), status, dueDate });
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
            {task ? "Edit Task" : "Create New Task"}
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
          <FormField label="Task Title" required error={error}>
            <TextInput
              value={title}
              onChange={(e) => {
                setTitle(e.target.value);
                if (error) setError("");
              }}
              placeholder="e.g., Implement responsive header"
            />
          </FormField>
          <FormField label="Description">
            <TextArea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional context or acceptance criteria..."
            />
          </FormField>
          <div className="grid grid-cols-2 gap-pm-md">
            <FormField label="Status">
              <SelectInput
                value={status}
                onChange={(e) => setStatus(e.target.value as TaskStatus)}
              >
                <option value="pending">Pending</option>
                <option value="in_progress">In Progress</option>
                <option value="completed">Completed</option>
              </SelectInput>
            </FormField>
            <FormField label="Due Date">
              <TextInput
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
              />
            </FormField>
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
            type="submit"
            variant="primary"
            label={task ? "Save Changes" : "Create Task"}
            labelClassName="text-label-lg"
          />
        </footer>
      </form>
    </dialog>
  );
}
