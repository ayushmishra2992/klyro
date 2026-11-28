"use client";

import Link from "next/link";
import { ArrowRight, History } from "lucide-react";

import type { InterviewHistoryItem } from "@/types/interview";

const STATUS: Record<string, string> = {
  completed: "Completed",
  in_progress: "In progress",
  created: "Not started",
};

export default function RecentInterviewsCard({ interviews }: { interviews: InterviewHistoryItem[] }) {
  const recent = interviews.slice(0, 4);

  return (
    <section className="k-card p-6" aria-labelledby="recent-heading">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-primary/10 p-2.5">
            <History className="h-5 w-5 text-brand" />
          </div>
          <h2 id="recent-heading" className="text-lg font-semibold">
            Recent assessments
          </h2>
        </div>
        {interviews.length > 0 && (
          <Link href="/dashboard/history" className="inline-flex items-center gap-1 text-sm font-medium text-brand hover:underline">
            History <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>

      {recent.length === 0 ? (
        <p className="mt-6 rounded-xl border border-dashed border-border bg-secondary p-6 text-center text-sm text-muted-foreground">
          No interviews yet.
        </p>
      ) : (
        <ul className="mt-3 divide-y divide-border">
          {recent.map((item) => (
            <li key={item.interview_id}>
              <Link
                href={
                  item.status === "completed"
                    ? `/dashboard/report/${item.interview_id}`
                    : `/dashboard/interview/${item.interview_id}`
                }
                className="flex items-center justify-between gap-4 py-3 hover:text-brand"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium">{item.title}</p>
                  <p className="text-xs text-muted-foreground">
                    {STATUS[item.status] ?? item.status}
                    {item.created_at ? ` · ${new Date(item.created_at).toLocaleDateString()}` : ""}
                  </p>
                </div>
                <span className="text-lg font-semibold tabular-nums">{item.score ?? "—"}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
