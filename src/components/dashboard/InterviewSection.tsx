"use client";

import { Button } from "@/components/ui/button";

interface InterviewSectionProps {
  interviewPreview: any;
  onStart: () => void;

  loading?: boolean;
}

export default function InterviewSection({
  onStart,
  interviewPreview,
  loading = false,
}: InterviewSectionProps) {
  return (
    <div className="rounded-2xl border border-border bg-card p-6 ">
      <h2 className="text-lg font-semibold">AI Generated Interview</h2>

      <p className="mt-1 text-sm text-muted-foreground">
        Review your interview before starting.
      </p>

      {!interviewPreview ? (
        <div className="mt-6 rounded-xl border border-dashed border-border p-6 text-center bg-secondary dark:bg-secondary/20">
          <p className="text-muted-foreground">
            Complete Resume & Job Analysis to generate your interview.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-6 space-y-5">
            <div>
              <p className="text-sm text-muted-foreground">Interview Title</p>

              <h3 className="mt-1 text-xl font-semibold">
                {interviewPreview.interview_title}
              </h3>
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div className="rounded-xl bg-secondary/20 p-4 text-center">
                <p className="text-xs text-muted-foreground">Difficulty</p>

                <p className="mt-2 font-semibold">
                  {interviewPreview.difficulty}
                </p>
              </div>

              <div className="rounded-xl bg-secondary/20 p-4 text-center">
                <p className="text-xs text-muted-foreground">Questions</p>

                <p className="mt-2 font-semibold">
                  {interviewPreview.total_questions}
                </p>
              </div>

              <div className="rounded-xl bg-secondary/20 p-4 text-center">
                <p className="text-xs text-muted-foreground">Duration</p>

                <p className="mt-2 font-semibold">
                  {interviewPreview.estimated_duration} min
                </p>
              </div>
            </div>

            <div>
              <p className="mb-2 text-sm text-muted-foreground">Categories</p>

              <div className="flex flex-wrap gap-2">
                {(interviewPreview.categories ?? []).map((category: string) => (
                  <span
                    key={category}
                    className="rounded-full bg-primary/10 px-3 py-1 text-sm"
                  >
                    {category}
                  </span>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-2 text-sm text-muted-foreground">Instructions</p>

              <ul className="list-disc space-y-2 pl-5 text-sm">
                {(interviewPreview.instructions ?? []).map(
                  (instruction: string) => (
                    <li key={instruction}>{instruction}</li>
                  ),
                )}
              </ul>
            </div>
          </div>

          <Button className="mt-8 w-full cursor-pointer text-white"  disabled={loading} onClick={onStart}>
            {loading
              ? "Loading..."
              : interviewPreview?.status === "created"
                ? "Start Interview"
                : interviewPreview?.status === "in_progress"
                  ? "Resume Interview"
                  : interviewPreview?.status === "completed"
                    ? "View Report"
                    : "Get Interview"}
          </Button>
        </>
      )}
    </div>
  );
}
