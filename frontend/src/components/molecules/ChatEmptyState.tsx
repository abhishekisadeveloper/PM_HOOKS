import { Icon } from "@/components/atoms/Icon";
import { BodySm, TitleLg } from "@/styles/Typography";

const promptSuggestions = [
  "Show my pending tasks.",
  "What needs attention?",
  "Create a new task.",
  "Summarize project progress.",
];

export function ChatEmptyState({
  onPromptClick,
}: {
  onPromptClick: (prompt: string) => void;
}) {
  return (
    <div className="my-auto py-pm-xl px-pm-md flex flex-col items-center text-center gap-pm-md">
      <div className="w-11 h-11 rounded-lg bg-primary text-on-primary flex items-center justify-center">
        <Icon name="sparkles" size={24} />
      </div>
      <div>
        <TitleLg as="h3" className="text-on-surface">
          Your project, powered by AI.
        </TitleLg>
        <BodySm as="p" className="text-on-surface-variant mt-pm-xs">
          Ask questions, manage tasks, and move your project forward.
        </BodySm>
      </div>
      <div className="w-full flex flex-col gap-pm-xs pt-pm-sm">
        {promptSuggestions.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => onPromptClick(prompt)}
            className="w-full text-left px-pm-md py-pm-sm rounded-default border border-outline bg-surface hover:bg-surface-hover text-body-sm text-on-surface transition-colors duration-state-change ease-state-change"
          >
            {prompt}
          </button>
        ))}
      </div>
    </div>
  );
}
