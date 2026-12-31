import { Icon } from "@/components/atoms/Icon";
import { AssistantMessageText, UserMessageBubble } from "@/components/molecules/ChatMessageBubble";
import { ToolResultCard } from "@/components/molecules/ToolResultCard";
import { ConfirmationCard } from "@/components/molecules/ConfirmationCard";
import { ChatEmptyState } from "@/components/molecules/ChatEmptyState";
import { ChatComposer } from "@/components/molecules/ChatComposer";
import { TitleMd } from "@/styles/Typography";
import type { Message } from "@/types";

interface AssistantPanelProps {
  projectName: string;
  messages: Message[];
  onSend: (text: string) => void;
  onClear: () => void;
  onClose: () => void;
  onConfirmAction: (messageIndex: number) => void;
  onRejectAction: (messageIndex: number) => void;
  sending?: boolean;
  resizeHandle?: React.ReactNode;
  className?: string;
  style?: React.CSSProperties;
}

export function AssistantPanel({
  projectName,
  messages,
  onSend,
  onClear,
  onClose,
  onConfirmAction,
  onRejectAction,
  sending = false,
  resizeHandle,
  className = "hidden lg:flex w-[var(--ds-layout-assistant)] shrink-0 min-h-screen bg-surface flex-col",
  style,
}: AssistantPanelProps) {
  return (
    <>
      {resizeHandle}
      <aside className={className} style={style}>
        <header className="px-pm-md py-pm-md border-b border-outline flex items-center justify-between gap-pm-sm">
          <div className="flex items-center gap-pm-sm min-w-0">
            <div className="w-8 h-8 rounded-default bg-primary text-on-primary flex items-center justify-center shrink-0">
              <Icon name="sparkles" size={18} />
            </div>
            <div className="min-w-0">
              <TitleMd as="h2" className="text-on-surface leading-tight">
                AI Assistant
              </TitleMd>
              <p className="text-label-sm text-on-surface-variant truncate">
                Working in{" "}
                <span className="text-on-surface font-medium">{projectName}</span>
              </p>
            </div>
          </div>
          <div className="flex items-center gap-pm-xs shrink-0">
            <button
              type="button"
              onClick={onClear}
              title="Clear conversation (preview empty state)"
              className="w-8 h-8 rounded-default flex items-center justify-center text-on-surface-variant hover:bg-surface-hover hover:text-on-surface"
            >
              <Icon name="restart" size={18} />
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Collapse assistant"
              className="w-8 h-8 rounded-default flex items-center justify-center text-on-surface-variant hover:bg-surface-hover hover:text-on-surface"
            >
              <Icon name="close" size={18} />
            </button>
          </div>
        </header>

        <div className="flex-1 p-pm-md overflow-y-auto flex flex-col gap-pm-md">
          {messages.length === 0 ? (
            <ChatEmptyState onPromptClick={onSend} />
          ) : (
            messages.map((msg, idx) => (
              <div key={idx} className="flex flex-col gap-pm-sm">
                {msg.role === "user" ? (
                  <UserMessageBubble text={msg.text} />
                ) : (
                  <>
                    <AssistantMessageText text={msg.text} />
                    {msg.tool && <ToolResultCard tool={msg.tool} />}
                    {msg.pendingAction && (
                      <ConfirmationCard
                        action={msg.pendingAction}
                        timerId={`pa-timer-${idx}`}
                        onConfirm={() => onConfirmAction(idx)}
                        onReject={() => onRejectAction(idx)}
                      />
                    )}
                  </>
                )}
              </div>
            ))
          )}
        </div>

        <ChatComposer onSubmit={onSend} sending={sending} />
      </aside>
    </>
  );
}
