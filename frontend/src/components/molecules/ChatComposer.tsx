import { useState, type FormEvent, type KeyboardEvent } from "react";
import { Icon } from "@/components/atoms/Icon";

interface ChatComposerProps {
  onSubmit: (text: string) => void;
  sending?: boolean;
}

export function ChatComposer({ onSubmit, sending = false }: ChatComposerProps) {
  const [value, setValue] = useState("");

  function handleSubmit(e?: FormEvent) {
    e?.preventDefault();
    const trimmed = value.trim();
    if (!trimmed) return;
    onSubmit(trimmed);
    setValue("");
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="p-pm-md border-t border-outline bg-surface flex flex-col gap-pm-sm"
    >
      <div className="relative rounded-md border border-outline-strong bg-surface focus-within:border-primary focus-within:ring-2 focus-within:ring-outline">
        <textarea
          rows={2}
          maxLength={2000}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about this project..."
          className="w-full resize-none border-0 bg-transparent px-pm-md pt-pm-sm pb-pm-xs text-body-md text-on-surface placeholder:text-on-surface-muted focus:ring-0 focus:outline-none"
        />
        <div className="flex items-center justify-between px-pm-md pb-pm-sm pt-pm-xs">
          <div className="flex items-center gap-pm-sm">
            <span className="text-label-sm text-on-surface-variant pm-tabular">
              {value.length}/2000
            </span>
            <span className="text-label-sm text-on-surface-variant hidden sm:inline">
              Enter to send
            </span>
          </div>
          <button
            type="submit"
            disabled={!value.trim() || sending}
            className="inline-flex items-center gap-pm-xs h-[var(--ds-control-tab)] px-pm-md rounded-default bg-primary text-on-primary hover:bg-primary-hover disabled:opacity-40 transition-colors duration-state-change ease-state-change text-label-md"
          >
            <span>{sending ? "Sending…" : "Send"}</span>
            <Icon name="arrow_up" size={16} />
          </button>
        </div>
      </div>
    </form>
  );
}
