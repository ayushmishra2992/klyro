"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";

import SkillList from "@/components/skills/SkillList";
import RecommendationsCard from "@/components/dashboard/RecommendationsCard";
import { getSkillProfile, getSkillRecommendations } from "@/services/skills";
import type { SkillProfile, SkillRecommendation } from "@/types/skills";

const GROUPS: { key: keyof SkillProfile["summary"]; label: string }[] = [
  { key: "strong", label: "Strong" },
  { key: "improving", label: "Improving" },
  { key: "needs_practice", label: "Needs practice" },
  { key: "stale", label: "Not practiced recently" },
];

export default function SkillsPage() {
  const [profile, setProfile] = useState<SkillProfile | null>(null);
  const [recs, setRecs] = useState<SkillRecommendation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getSkillProfile(), getSkillRecommendations()])
      .then(([p, r]) => {
        if (cancelled) return;
        setProfile(p);
        setRecs(r);
      })
      .catch(() => toast.error("Could not load your skill profile."))
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Skills</h1>
        <p className="mt-1 text-muted-foreground">
          Built from {profile?.interviews_count ?? 0} completed{" "}
          {profile?.interviews_count === 1 ? "interview" : "interviews"}. Scores are out of 100 and weight recent
          interviews more.
        </p>
      </div>

      {!loading && profile && profile.skills.length > 0 && (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {GROUPS.map(({ key, label }) => (
            <div key={key} className="k-card p-4">
              <p className="text-2xl font-semibold">{profile.summary[key].length}</p>
              <p className="text-sm text-muted-foreground">{label}</p>
              {profile.summary[key].length > 0 && (
                <p className="mt-2 line-clamp-2 text-xs text-muted-foreground">{profile.summary[key].join(", ")}</p>
              )}
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <section className="k-card p-6" aria-labelledby="all-skills-heading">
          <h2 id="all-skills-heading" className="text-lg font-semibold">
            All assessed skills
          </h2>
          <p className="text-sm text-muted-foreground">Weakest first.</p>
          {loading ? (
            <div className="mt-6 h-48 animate-pulse rounded-xl bg-secondary" />
          ) : !profile || profile.skills.length === 0 ? (
            <p className="mt-6 rounded-xl border border-dashed border-border bg-secondary p-6 text-center text-sm text-muted-foreground">
              Complete an interview to start your skill profile.
            </p>
          ) : (
            <div className="mt-2">
              <SkillList skills={profile.skills} showGaps />
            </div>
          )}
        </section>

        <RecommendationsCard recommendations={recs} loading={loading} />
      </div>
    </main>
  );
}
