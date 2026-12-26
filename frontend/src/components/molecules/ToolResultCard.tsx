import { useState } from "react";
import { Icon } from "@/components/atoms/Icon";
import { Mono } from "@/styles/Typography";
import type { DemoToolCall } from "@/lib/placeholders";

export function ToolResultCard({ tool }: { tool: DemoToolCall }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-default border border-outline bg-surface-app p-pm-sm flex flex-col gap-pm-xs">
      <div className="flex items-center justify-between gap-pm-sm">
        <div className="flex items-center gap-pm-sm">
          <Icon name="check_circle" size={16} className="text-success" />
          <span className="text-label-md text-on-surface">{tool.summary}</span>
          <Mono className="text-on-surface-variant">{tool.name}</Mono>
        </div>
        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="text-label-sm text-on-surface font-medium hover:underline"
        >
          {expanded ? "Hide" : "Details"}
        </button>
      </div>
      {expanded && (
        <div className="pt-pm-xs border-t border-outline font-mono text-mono-sm text-on-surface-subtle flex flex-col gap-pm-xs">
          <div>
            <span className="text-on-surface-variant">Arguments:</span> {tool.args}
          </div>
          <div>
            <span className="text-on-surface-variant">Result:</span> {tool.result}
          </div>
        </div>
      )}
    </div>
  );
}
