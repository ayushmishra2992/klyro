"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Map as MapIcon } from "lucide-react";

import { getRoadmap } from "@/services/roadmap";
import type { Roadmap } from "@/types/roadmap";

/** Dashboard summary: progress and the next three open topics. */
export default function RoadmapCard({ jobId }: { jobId: string }) {
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    getRoadmap(jobId)
      .then((data) => {
        if (!cancelled) {
          setRoadmap(data);
          setMessage(null);
        }
      })
      .catch(() => {
        if (!cancelled) setMessage("Run an analysis to get a personalized roadmap.");
      });
    return () => {
      cancelled = true;
    };
  }, [jobId]);

  const next = (roadmap?.items ?? []).filter((i) => i.status === "todo" || i.status === "in_progress").slice(0, 3);
  const pct = roadmap?.progress.total ? Math.round((roadmap.progress.done / roadmap.progress.total) * 100) : 0;

  return (
    <section className="k-card p-6" aria-labelledby="roadmap-card-heading">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-primary/10 p-2.5">
            <MapIcon className="h-5 w-5 text-brand" />
          </div>
          <h2 id="roadmap-card-heading" className="text-lg font-semibold">
            Preparation roadmap
          </h2>
        </div>
        {roadmap && (
          <Link href="/dashboard/roadmap" className="inline-flex items-center gap-1 text-sm font-medium text-brand hover:underline">
            Open <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>

      {!jobId || message ? (
        <p className="mt-6 rounded-xl border border-dashed border-border bg-secondary p-6 text-center text-sm text-muted-foreground">
          {message ?? "Add a target role to get a personalized roadmap."}
        </p>
      ) : !roadmap ? (
        <div className="mt-6 h-24 animate-pulse rounded-xl bg-secondary" />
      ) : (
        <>
          <div className="mt-4 flex items-center justify-between text-sm">
            <span className="text-muted-foreground">
              {roadmap.progress.done} of {roadmap.progress.total} topics done
            </span>
            <span className="tabular-nums">{pct}%</span>
          </div>
          <div className="mt-2 h-2 w-full rounded-full bg-secondary" role="meter" aria-label="Roadmap progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
            <div className="h-2 rounded-full" style={{ width: `${pct}%`, background: "var(--chart-1)" }} />
          </div>
          {next.length > 0 && (
            <ol className="mt-4 space-y-2">
              {next.map((item) => (
                <li key={item.id} className="rounded-xl bg-secondary p-3">
                  <p className="font-medium">{item.title}</p>
                  <p className="mt-0.5 line-clamp-1 text-sm text-muted-foreground">{item.why[0]?.detail}</p>
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </section>
  );
}
