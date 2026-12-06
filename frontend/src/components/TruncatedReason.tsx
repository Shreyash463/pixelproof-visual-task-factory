import React, { useState } from "react";

interface TruncatedReasonProps {
  text: string;
  maxChars?: number;
}

export const TruncatedReason: React.FC<TruncatedReasonProps> = ({ text, maxChars = 160 }) => {
  const [expanded, setExpanded] = useState(false);
  const clean = text.trim();
  if (!clean) return null;

  const isLong = clean.length > maxChars;
  const shown =
    !isLong || expanded ? clean : `${clean.slice(0, maxChars).replace(/\s+\S*$/, "")}…`;

  return (
    <div className="mt-1 text-[11px] font-sans text-lab-muted leading-snug break-words overflow-hidden">
      <span>{shown}</span>
      {isLong && (
        <button
          type="button"
          aria-expanded={expanded}
          onClick={() => setExpanded((prev) => !prev)}
          className="ml-1.5 inline font-mono text-[10px] font-semibold text-lab-blueBright underline-offset-2 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright rounded"
        >
          {expanded ? "Show less" : "Show more"}
        </button>
      )}
    </div>
  );
};
