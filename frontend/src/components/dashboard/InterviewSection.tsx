"use client";

import { Clock, Gauge, ListChecks, UserRound } from "lucide-react";

import { Button } from "@/components/ui/button";
import { INTERVIEW_MODES, type InterviewPreview } from "@/types/interview";

interface InterviewSectionProps {
  interviewPreview: InterviewPreview | null;
  onStart: () => void;
  loading?: boolean;
}

const ACTION_LABEL: Record<string, string> = {
  created: "Start interview",
  in_progress: "Resume interview",
  completed: "View report",
};

export default function InterviewSection({ onStart, interviewPreview, loading = false }: InterviewSectionProps) {
  const modeLabel = INTERVIEW_MODES.find((m) => m.value === interviewPreview?.mode)?.label;

  return (
    <section className="k-card p-6" aria-labelledby="interview-preview-heading">
      <h2 id="interview-preview-heading" className="text-lg font-semibold">
        Your next interview
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">Review the session before you start.</p>

      {!interviewPreview ? (
        <div className="mt-6 rounded-xl border border-dashed border-border bg-secondary p-6 text-center">
          <p className="text-sm text-muted-foreground">
            Add your resume and a job description, then click &ldquo;Analyze &amp; generate interview&rdquo;.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-5 space-y-5">
            <div>
              <p className="text-xs uppercase tracking-wider text-muted-foreground">Interview</p>
              <h3 className="mt-1 text-xl font-semibold">{interviewPreview.interview_title}</h3>
            </div>

            <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                { icon: Gauge, label: "Difficulty", value: interviewPreview.difficulty },
                { icon: ListChecks, label: "Questions", value: `Up to ${interviewPreview.total_questions}` },
                { icon: Clock, label: "Duration", value: `~${interviewPreview.estimated_duration} min` },
                { icon: UserRound, label: "Interviewer", value: modeLabel ?? "Technical" },
              ].map(({ icon: Icon, label, value }) => (
                <div key={label} className="rounded-xl bg-secondary p-3">
                  <dt className="flex items-center gap-1.5 text-xs text-muted-foreground">
                    <Icon className="h-3.5 w-3.5" /> {label}
                  </dt>
                  <dd className="mt-1 text-sm font-semibold">{value}</dd>
                </div>
              ))}
            </dl>

            {!!interviewPreview.categories?.length && (
              <div className="flex flex-wrap gap-2">
                {interviewPreview.categories.map((category) => (
                  <span key={category} className="k-chip">
                    {category}
                  </span>
                ))}
              </div>
            )}

            {!!interviewPreview.instructions?.length && (
              <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground">
                {interviewPreview.instructions.map((instruction) => (
                  <li key={instruction}>{instruction}</li>
                ))}
              </ul>
            )}
          </div>

          <Button className="mt-6 h-10 w-full" disabled={loading} onClick={onStart}>
            {loading ? "Loading…" : ACTION_LABEL[interviewPreview.status] ?? "Open interview"}
          </Button>
        </>
      )}
    </section>
  );
}
