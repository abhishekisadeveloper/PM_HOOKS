import { Body } from "@/styles/Typography";

export function UserMessageBubble({ text }: { text: string }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[85%] rounded-lg bg-surface-secondary px-pm-md py-pm-sm text-body-md text-on-surface">
        {text}
      </div>
    </div>
  );
}

export function AssistantMessageText({ text }: { text: string }) {
  return <Body className="text-on-surface leading-relaxed">{text}</Body>;
}
