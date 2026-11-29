"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Calendar, Clock, Eye, RotateCcw, Search, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { createInterview, deleteInterview, getMyInterviews } from "@/services/interview";
import { averageScore, bestScore } from "@/lib/stats";
import { getErrorMessage } from "@/lib/errors";
import { cn } from "@/lib/utils";
import type { InterviewHistoryItem } from "@/types/interview";

const STATUS_STYLE: Record<string, string> = {
  completed: "bg-success/15 text-success",
  in_progress: "bg-warning/15 text-warning",
  created: "bg-primary/15 text-brand",
};

const STATUS_LABEL: Record<string, string> = {
  completed: "Completed",
  in_progress: "In progress",
  created: "Not started",
};

function formatDate(value: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export default function HistoryPage() {
  const router = useRouter();
  const [search, setSearch] = useState("");
  const [interviews, setInterviews] = useState<InterviewHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [retaking, setRetaking] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getMyInterviews()
      .then((data: InterviewHistoryItem[]) => {
        if (!cancelled) setInterviews(data);
      })
      .catch(() => toast.error("Failed to load interviews."))
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = useMemo(
    () => interviews.filter((item) => item.title.toLowerCase().includes(search.toLowerCase())),
    [interviews, search],
  );

  const handleDelete = async (id: string) => {
    try {
      await deleteInterview(id);
      toast.success("Interview deleted.");
      setInterviews((prev) => prev.filter((i) => i.interview_id !== id));
    } catch {
      toast.error("Delete failed.");
    }
  };

  const handleRetake = async (item: InterviewHistoryItem) => {
    if (!item.job_id) return;
    setRetaking(item.interview_id);
    try {
      await createInterview(item.job_id);
      toast.success("New interview generated for this role.");
      router.push("/dashboard");
    } catch (error: unknown) {
      toast.error(getErrorMessage(error, "Could not create a new interview."));
      setRetaking(null);
    }
  };

  if (loading) {
    return (
      <div className="flex h-[60vh] items-center justify-center" role="status">
        <p className="text-muted-foreground">Loading interviews…</p>
      </div>
    );
  }

  const stats = [
    { label: "Total interviews", value: interviews.length },
    { label: "Average score", value: averageScore(interviews) },
    { label: "Best score", value: bestScore(interviews) },
  ];

  return (
    <main className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Interview history</h1>
          <p className="mt-1 text-muted-foreground">Review your previous interviews and reports.</p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            className="k-input pl-10"
            placeholder="Search interviews…"
            aria-label="Search interviews"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {stats.map((s) => (
          <div key={s.label} className="k-card p-5">
            <p className="text-3xl font-semibold">{s.value}</p>
            <p className="mt-1 text-sm text-muted-foreground">{s.label}</p>
          </div>
        ))}
      </div>

      {filtered.length === 0 && (
        <div className="k-card p-10 text-center text-muted-foreground">
          {interviews.length ? "No interviews match your search." : "You haven't taken any interviews yet."}
        </div>
      )}

      <div className="space-y-4">
        {filtered.map((interview) => (
          <article key={interview.interview_id} className="k-card p-5 sm:p-6">
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <h2 className="truncate text-lg font-semibold">{interview.title}</h2>
                <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground">
                  <span className="flex items-center gap-1.5">
                    <Calendar size={14} />
                    {formatDate(interview.created_at)}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Clock size={14} />
                    {interview.duration} min
                  </span>
                  <span>{interview.difficulty}</span>
                  {interview.mode && <span className="capitalize">{interview.mode} interviewer</span>}
                  <span
                    className={cn(
                      "rounded-full px-2.5 py-0.5 text-xs font-medium",
                      STATUS_STYLE[interview.status] ?? STATUS_STYLE.created,
                    )}
                  >
                    {interview.status === "completed" && interview.report_status && interview.report_status !== "ready"
                      ? interview.report_status === "failed"
                        ? "Report failed"
                        : "Generating report"
                      : STATUS_LABEL[interview.status] ?? interview.status}
                  </span>
                </div>
              </div>

              <div className="shrink-0 text-right">
                <p className="text-3xl font-semibold text-brand">{interview.score ?? "—"}</p>
                <p className="text-xs text-muted-foreground">Overall score</p>
              </div>
            </div>

            <div className="mt-5 flex flex-wrap gap-2">
              <Button
                className="h-9 px-3"
                onClick={() =>
                  router.push(
                    interview.status === "completed"
                      ? `/dashboard/report/${interview.interview_id}`
                      : `/dashboard/interview/${interview.interview_id}`,
                  )
                }
              >
                <Eye className="mr-1 h-4 w-4" />
                {interview.status === "completed" ? "View report" : "Resume interview"}
              </Button>

              {interview.job_id && (
                <Button
                  variant="outline"
                  className="h-9 px-3"
                  disabled={retaking !== null}
                  onClick={() => handleRetake(interview)}
                >
                  <RotateCcw className="mr-1 h-4 w-4" />
                  {retaking === interview.interview_id ? "Generating…" : "Retake interview"}
                </Button>
              )}

              <AlertDialog>
                <AlertDialogTrigger
                  render={
                    <Button variant="destructive" className="h-9 px-3">
                      <Trash2 className="mr-1 h-4 w-4" />
                      Delete
                    </Button>
                  }
                />
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Delete this interview?</AlertDialogTitle>
                    <AlertDialogDescription>
                      The interview and its report will be permanently removed from your account.
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancel</AlertDialogCancel>
                    <AlertDialogAction
                      className="bg-destructive text-white hover:bg-destructive/90"
                      onClick={() => handleDelete(interview.interview_id)}
                    >
                      Delete
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </article>
        ))}
      </div>
    </main>
  );
}
