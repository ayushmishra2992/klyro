"use client";

import { BadgeCheck, Sparkles } from "lucide-react";

import { cn } from "@/lib/utils";
import type { RoadmapItem, RoadmapStatus } from "@/types/roadmap";

const KIND_LABEL = { skill: "Skill", project: "Project", concept: "Concept" };

const STATUS_OPTIONS: { value: "todo" | "in_progress" | "done"; label: string }[] = [
  { value: "todo", label: "To do" },
  { value: "in_progress", label: "In progress" },
  { value: "done", label: "Done" },
];

interface Props {
  item: RoadmapItem;
  busy?: boolean;
  onStatus: (status: "todo" | "in_progress" | "done") => void;
}

function statusBadge(status: RoadmapStatus) {
  if (status === "verified")
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-success/15 px-2.5 py-0.5 text-xs font-medium text-success">
        <BadgeCheck className="h-3.5 w-3.5" aria-hidden /> Verified in an interview
      </span>
    );
  if (status === "done")
    return (
      <span className="rounded-full bg-primary/15 px-2.5 py-0.5 text-xs font-medium text-brand">
        Will be reassessed next interview
      </span>
    );
  return null;
}

export default function RoadmapItemCard({ item, busy, onStatus }: Props) {
  return (
    <li className="k-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-secondary text-sm font-semibold tabular-nums">
            {item.order}
          </span>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-semibold">{item.title}</h3>
              <span className="k-chip py-0.5">{KIND_LABEL[item.kind]}</span>
              {!item.ranked && <span className="k-chip py-0.5">No longer a priority</span>}
            </div>
            <div className="mt-1">{statusBadge(item.status)}</div>
          </div>
        </div>

        {item.status !== "verified" && (
          <div className="inline-flex rounded-lg border border-border p-0.5" role="radiogroup" aria-label={`Status of ${item.title}`}>
            {STATUS_OPTIONS.map((o) => (
              <button
                key={o.value}
                type="button"
                role="radio"
                aria-checked={item.status === o.value}
                disabled={busy}
                onClick={() => onStatus(o.value)}
                className={cn(
                  "rounded-md px-2.5 py-1 text-xs font-medium disabled:opacity-50",
                  item.status === o.value ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground",
                )}
              >
                {o.label}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Why this is on your plan</h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm">
            {item.why.map((e, i) => (
              <li key={`${e.type}-${i}`}>{e.detail}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">What to do</h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm">
            {item.activities.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
      </div>

      {item.practice_questions.length > 0 && (
        <div className="mt-4 rounded-xl bg-secondary p-3">
          <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            <Sparkles className="h-3.5 w-3.5" aria-hidden /> AI-generated practice questions
          </h4>
          <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm">
            {item.practice_questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
      )}
    </li>
  );
}
