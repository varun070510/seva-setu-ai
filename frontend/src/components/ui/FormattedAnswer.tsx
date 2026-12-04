import React from "react";
import { ExternalLink } from "lucide-react";

const URL_REGEX = /(https?:\/\/[^\s)<>]+)/g;

function renderInlineSegments(text: string): React.ReactNode[] {
  const parts = text.split(URL_REGEX);
  const nodes: React.ReactNode[] = [];

  parts.forEach((part, idx) => {
    if (!part) return;
    if (/^https?:\/\//.test(part)) {
      const cleaned = part.replace(/[.,;:]+$/, "");
      const trailing = part.slice(cleaned.length);
      nodes.push(
        <a
          key={`url-${idx}`}
          href={cleaned}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-0.5 font-semibold text-teal-700 underline decoration-teal-400 underline-offset-2 hover:text-teal-900 break-all"
        >
          <span>{cleaned}</span>
          <ExternalLink className="inline h-3 w-3 shrink-0" />
        </a>
      );
      if (trailing) nodes.push(<span key={`trail-${idx}`}>{trailing}</span>);
      return;
    }

    const boldParts = part.split(/(\*\*[^*]+\*\*)/g);
    boldParts.forEach((bPart, bIdx) => {
      if (!bPart) return;
      if (bPart.startsWith("**") && bPart.endsWith("**") && bPart.length > 4) {
        nodes.push(
          <strong key={`b-${idx}-${bIdx}`} className="font-semibold text-slate-900">
            {bPart.slice(2, -2)}
          </strong>
        );
      } else {
        nodes.push(<span key={`t-${idx}-${bIdx}`}>{bPart}</span>);
      }
    });
  });

  return nodes;
}

export function stripMarkdownForSpeech(markdown: string): string {
  return markdown
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/#+\s*/g, "")
    .replace(/https?:\/\/[^\s)]+/g, "the official government website")
    .replace(/^[-•]\s+/gm, "")
    .replace(/\s+/g, " ")
    .trim();
}

export const FormattedAnswer: React.FC<{ content: string }> = ({ content }) => {
  const lines = content.split("\n");
  const elements: React.ReactNode[] = [];

  let i = 0;
  while (i < lines.length) {
    const trimmed = lines[i].trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Standalone bold section heading like **Direct Answer**
    if (trimmed.startsWith("**") && trimmed.endsWith("**") && !trimmed.slice(2, -2).includes("**")) {
      elements.push(
        <h4
          key={`h-${i}`}
          className="mt-3 first:mt-0 border-b border-slate-200/80 pb-1 text-xs font-bold uppercase tracking-wide text-[#0F2744]"
        >
          {trimmed.slice(2, -2)}
        </h4>
      );
      i += 1;
      continue;
    }

    // Bullet list items
    if (trimmed.startsWith("- ") || trimmed.startsWith("• ")) {
      const items: string[] = [];
      while (i < lines.length && (lines[i].trim().startsWith("- ") || lines[i].trim().startsWith("• "))) {
        items.push(lines[i].trim().slice(2).trim());
        i += 1;
      }
      elements.push(
        <ul key={`ul-${i}`} className="my-1.5 space-y-1 pl-4 text-sm text-slate-700 list-disc">
          {items.map((item, j) => (
            <li key={j} className="leading-relaxed">
              {renderInlineSegments(item)}
            </li>
          ))}
        </ul>
      );
      continue;
    }

    // Numbered list items
    if (/^\d+\.\s+/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s+/, ""));
        i += 1;
      }
      elements.push(
        <ol key={`ol-${i}`} className="my-1.5 space-y-1 pl-4 text-sm text-slate-700 list-decimal">
          {items.map((item, j) => (
            <li key={j} className="leading-relaxed">
              {renderInlineSegments(item)}
            </li>
          ))}
        </ol>
      );
      continue;
    }

    elements.push(
      <p key={`p-${i}`} className="my-1 text-sm leading-relaxed text-slate-800">
        {renderInlineSegments(trimmed)}
      </p>
    );
    i += 1;
  }

  return <div className="space-y-1">{elements}</div>;
};
