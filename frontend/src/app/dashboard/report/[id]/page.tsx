"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";

import ImprovementCard from "@/components/report/ImprovementCard";
import OverallScore from "@/components/report/OverallScore";
import ProjectClaims from "@/components/report/ProjectClaims";
import QuestionReview from "@/components/report/QuestionReview";
import ReportActions from "@/components/report/ReportActions";
import ReplayView from "@/components/report/ReplayView";
import CommunicationSummaryCard from "@/components/report/CommunicationSummaryCard";
import SkillBreakdown from "@/components/report/SkillBreakdown";
import StrengthsCard from "@/components/report/StrengthsCard";
import { getErrorMessage } from "@/lib/errors";
import { generateInterviewPDF } from "@/lib/generateReport";
import { MAX_POLL_MS, getReport, nextPollDelay, retryReport, type ReportJobState } from "@/services/report";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { INTERVIEW_MODES, type InterviewReport } from "@/types/interview";

export default function ReportPage() {
  const params = useParams();
  const interviewId = params.id as string;

  const [report, setReport] = useState<InterviewReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [job, setJob] = useState<ReportJobState | null>(null);
  const [timedOut, setTimedOut] = useState(false);
  const [pollKey, setPollKey] = useState(0);
  const [view, setView] = useState<"summary" | "replay">("summary");

  // M8.4: the report is generated in the background; poll with backoff.
  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const started = Date.now();

    const poll = async (attempt: number) => {
      try {
        const result = await getReport(interviewId);
        if (cancelled) return;
        if (result.ready) {
          setReport(result.report);
          setJob(null);
          setLoading(false);
          return;
        }
        setJob(result.state);
        setLoading(false);
        if (result.state.status === "failed") return;
        if (Date.now() - started > MAX_POLL_MS) {
          setTimedOut(true);
          return;
        }
        timer = setTimeout(() => void poll(attempt + 1), nextPollDelay(attempt));
      } catch (e: unknown) {
        if (!cancelled) {
          setError(getErrorMessage(e, "Could not load this report."));
          setLoading(false);
        }
      }
    };
    void poll(0);
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [interviewId, pollKey]);

  const retry = async () => {
    try {
      await retryReport(interviewId);
      setJob({ status: "pending", attempts: 0 });
      setTimedOut(false);
      setPollKey((k) => k + 1);
    } catch (e: unknown) {
      toast.error(getErrorMessage(e, "Could not retry the report."));
    }
  };

  if (loading) {
    return (
      <div className="flex h-[60vh] items-center justify-center text-muted-foreground" role="status">
        Loading report…
      </div>
    );
  }

  if (!report && job) {
    const failed = job.status === "failed";
    return (
      <div className="k-card mx-auto mt-10 max-w-lg p-8 text-center" role="status" aria-live="polite">
        {!failed && !timedOut && (
          <div className="mx-auto mb-5 h-10 w-10 animate-spin rounded-full border-4 border-primary border-t-transparent" />
        )}
        <h1 className="text-xl font-semibold">
          {failed
            ? "We couldn't generate your report"
            : timedOut
              ? "Still working on it"
              : "Generating your report…"}
        </h1>
        <p className="mt-2 text-muted-foreground">
          {failed
            ? "The AI service didn't respond after several attempts. Your answers are saved."
            : timedOut
              ? "This is taking longer than usual. You can check back from your interview history."
              : "Your answers are being reviewed. This usually takes under a minute."}
        </p>
        {(failed || timedOut) && (
          <Button
            className="mt-5"
            onClick={
              failed
                ? retry
                : () => {
                    setTimedOut(false);
                    setPollKey((k) => k + 1);
                  }
            }
          >
            {failed ? "Try again" : "Check again"}
          </Button>
        )}
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="k-card mx-auto mt-10 max-w-lg p-8 text-center">
        <h1 className="text-xl font-semibold">Report unavailable</h1>
        <p className="mt-2 text-muted-foreground">{error ?? "This report could not be found."}</p>
      </div>
    );
  }

  const modeLabel = INTERVIEW_MODES.find((m) => m.value === report.mode)?.label;

  return (
    <main className="mx-auto max-w-5xl space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="eyebrow">Interview report</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Your results</h1>
          {modeLabel && <p className="mt-1 text-sm text-muted-foreground">{modeLabel} interviewer</p>}
        </div>
        <ReportActions onDownload={() => generateInterviewPDF(report)} />
      </div>

      <div
        className="inline-flex rounded-xl border border-border p-1"
        role="tablist"
        aria-label="Report view"
      >
        {(["summary", "replay"] as const).map((v) => (
          <button
            key={v}
            type="button"
            role="tab"
            aria-selected={view === v}
            onClick={() => setView(v)}
            className={`rounded-lg px-4 py-1.5 text-sm font-medium ${
              view === v
                ? "bg-primary text-primary-foreground"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {v === "summary" ? "Summary" : "Replay"}
          </button>
        ))}
      </div>

      {view === "replay" ? (
        <ReplayView questions={report.questions ?? []} />
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-[1fr_1.3fr]">
            <OverallScore
              score={report.overall_score}
              rating={report.overall_rating}
              recommendation={report.hiring_recommendation}
              questions={report.total_questions}
            />
            <section className="k-card p-6" aria-labelledby="feedback-heading">
              <h2 id="feedback-heading" className="text-lg font-semibold">
                Overall feedback
              </h2>
              <p className="mt-3 leading-7 text-muted-foreground">{report.final_feedback}</p>
            </section>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <StrengthsCard strengths={report.strengths} />
            <ImprovementCard improvements={report.improvement_areas} />
          </div>

          <CommunicationSummaryCard summary={report.communication_summary} />

          <SkillBreakdown skills={report.skill_scores ?? []} />

          <ProjectClaims claims={report.project_claims ?? []} />

          <QuestionReview questions={report.questions ?? []} />
        </>
      )}
    </main>
  );
}
