"use client";

import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import FocusView from "@/components/roadmap/FocusView";
import RoadmapItemCard from "@/components/roadmap/RoadmapItemCard";
import { getErrorMessage } from "@/lib/errors";
import { getMyJobs } from "@/services/job";
import { getInterviewFocus, getRoadmap, refreshRoadmap, updateRoadmapItem } from "@/services/roadmap";
import type { InterviewFocus, Roadmap } from "@/types/roadmap";

interface Job {
  _id: string;
  title: string;
  company: string;
}

export default function RoadmapPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [jobId, setJobId] = useState<string | null>(null);
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [focus, setFocus] = useState<InterviewFocus | null>(null);
  const [view, setView] = useState<"roadmap" | "focus">("roadmap");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyItem, setBusyItem] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  // Jobs are returned newest first; default to the latest target role.
  useEffect(() => {
    let cancelled = false;
    getMyJobs()
      .then((list: Job[]) => {
        if (cancelled) return;
        setJobs(list);
        if (list.length) setJobId(list[0]._id);
        else {
          setError("Add a target role on the dashboard to get a preparation roadmap.");
          setLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("Could not load your target roles.");
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      setError(null);
      setFocus(null);
      try {
        const data = await getRoadmap(jobId);
        if (!cancelled) setRoadmap(data);
      } catch (e: unknown) {
        if (!cancelled) {
          setRoadmap(null);
          setError(getErrorMessage(e, "Could not build your roadmap."));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [jobId]);

  useEffect(() => {
    if (view !== "focus" || !jobId || focus || !roadmap) return;
    let cancelled = false;
    getInterviewFocus(jobId)
      .then((data) => {
        if (!cancelled) setFocus(data);
      })
      .catch((e: unknown) => toast.error(getErrorMessage(e, "Could not load interview focus.")));
    return () => {
      cancelled = true;
    };
  }, [view, jobId, focus, roadmap]);

  const setStatus = async (itemId: string, status: "todo" | "in_progress" | "done") => {
    if (!jobId) return;
    setBusyItem(itemId);
    try {
      setRoadmap(await updateRoadmapItem(jobId, itemId, status));
      setFocus(null);
    } catch (e: unknown) {
      toast.error(getErrorMessage(e, "Could not update this item."));
    } finally {
      setBusyItem(null);
    }
  };

  const refresh = async () => {
    if (!jobId) return;
    setRefreshing(true);
    try {
      setRoadmap(await refreshRoadmap(jobId));
      setFocus(null);
      toast.success("Roadmap updated from your latest results.");
    } catch (e: unknown) {
      toast.error(getErrorMessage(e, "Could not refresh the roadmap."));
    } finally {
      setRefreshing(false);
    }
  };

  const pct = roadmap && roadmap.progress.total ? Math.round((roadmap.progress.done / roadmap.progress.total) * 100) : 0;

  return (
    <main className="mx-auto max-w-5xl space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Preparation roadmap</h1>
          <p className="mt-1 text-muted-foreground">
            A plan built from your resume, the job description and your interview results.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {jobs.length > 1 && (
            <select
              aria-label="Target role"
              className="k-input h-10 w-auto py-0"
              value={jobId ?? ""}
              onChange={(e) => setJobId(e.target.value)}
            >
              {jobs.map((j) => (
                <option key={j._id} value={j._id}>
                  {j.title} · {j.company}
                </option>
              ))}
            </select>
          )}
          {roadmap && (
            <Button variant="outline" className="h-10" onClick={refresh} disabled={refreshing}>
              <RefreshCw className={`mr-1.5 h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
              {refreshing ? "Refreshing…" : "Refresh"}
            </Button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="space-y-3" role="status" aria-label="Loading roadmap">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-32 animate-pulse rounded-2xl bg-secondary" />
          ))}
        </div>
      ) : error || !roadmap ? (
        <p className="k-card p-8 text-center text-muted-foreground">{error ?? "No roadmap yet."}</p>
      ) : (
        <>
          <section className="k-card p-5" aria-label="Progress">
            <div className="flex items-center justify-between text-sm">
              <span className="font-medium">
                {roadmap.role ? `${roadmap.role} · ` : ""}
                {roadmap.progress.done} of {roadmap.progress.total} topics done
              </span>
              <span className="tabular-nums text-muted-foreground">{pct}%</span>
            </div>
            <div
              className="mt-3 h-2 w-full rounded-full bg-secondary"
              role="meter"
              aria-label="Roadmap progress"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={pct}
            >
              <div className="h-2 rounded-full" style={{ width: `${pct}%`, background: "var(--chart-1)" }} />
            </div>
            {roadmap.next_reassessment?.topics.length ? (
              <p className="mt-3 text-sm text-muted-foreground">
                Your next interview for this role will reassess: {roadmap.next_reassessment.topics.join(", ")}.
              </p>
            ) : (
              <p className="mt-3 text-sm text-muted-foreground">
                Mark a topic as done when you&apos;re ready — your next interview will check it.
              </p>
            )}
          </section>

          <div className="inline-flex rounded-xl border border-border p-1" role="tablist" aria-label="Roadmap view">
            {(["roadmap", "focus"] as const).map((v) => (
              <button
                key={v}
                type="button"
                role="tab"
                aria-selected={view === v}
                onClick={() => setView(v)}
                className={`rounded-lg px-4 py-1.5 text-sm font-medium ${
                  view === v ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground"
                }`}
              >
                {v === "roadmap" ? "Roadmap" : "Interview focus"}
              </button>
            ))}
          </div>

          {view === "roadmap" ? (
            <ol className="space-y-4">
              {roadmap.items.map((item) => (
                <RoadmapItemCard
                  key={item.id}
                  item={item}
                  busy={busyItem === item.id}
                  onStatus={(status) => setStatus(item.id, status)}
                />
              ))}
            </ol>
          ) : focus ? (
            <FocusView focus={focus} />
          ) : (
            <div className="h-40 animate-pulse rounded-2xl bg-secondary" role="status" aria-label="Loading focus" />
          )}
        </>
      )}
    </main>
  );
}
