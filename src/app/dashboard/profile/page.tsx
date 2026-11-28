"use client";

import { useEffect, useState } from "react";
import { BadgeCheck, Briefcase, Calendar, FileText, Mail, Target, Trophy } from "lucide-react";

import { getProfile, type UserProfile } from "@/services/auth";
import { getDashboardStats } from "@/services/interview";
import { getMyResume } from "@/services/resume";
import { getMyJobs } from "@/services/job";
import { cn } from "@/lib/utils";

interface Stats {
  total_interviews: number;
  average_score: number;
  best_score: number;
}

function StatusPill({ ok, yes, no }: { ok: boolean; yes: string; no: string }) {
  return (
    <span
      className={cn(
        "rounded-full px-2.5 py-0.5 text-xs font-medium",
        ok ? "bg-success/15 text-success" : "bg-secondary text-muted-foreground",
      )}
    >
      {ok ? yes : no}
    </span>
  );
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [stats, setStats] = useState<Stats>({ total_interviews: 0, average_score: 0, best_score: 0 });
  const [resumeUploaded, setResumeUploaded] = useState(false);
  const [jobUploaded, setJobUploaded] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [user, dashboard, resume, jobs] = await Promise.all([
          getProfile(),
          getDashboardStats(),
          // The endpoint returns null (not an error) when no resume exists.
          getMyResume().catch(() => null),
          getMyJobs().catch(() => []),
        ]);
        setProfile(user);
        setStats(dashboard);
        setResumeUploaded(Boolean(resume));
        setJobUploaded(Array.isArray(jobs) && jobs.length > 0);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  if (loading) {
    return (
      <div className="flex h-[60vh] items-center justify-center text-muted-foreground" role="status">
        Loading…
      </div>
    );
  }

  if (!profile) return null;

  const memberSince = profile.created_at
    ? new Date(profile.created_at).toLocaleDateString(undefined, { year: "numeric", month: "long" })
    : null;

  const statCards = [
    { icon: Trophy, label: "Completed interviews", value: stats.total_interviews },
    { icon: Target, label: "Average score", value: `${stats.average_score}%` },
    { icon: BadgeCheck, label: "Best score", value: `${stats.best_score}%` },
  ];

  return (
    <main className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Profile</h1>
        <p className="mt-1 text-muted-foreground">Your account and interview progress.</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_1.4fr]">
        <section className="k-card flex flex-col items-center p-6 text-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary text-2xl font-semibold text-primary-foreground">
            {profile.name.charAt(0).toUpperCase()}
          </div>
          <h2 className="mt-4 text-xl font-semibold">{profile.name}</h2>
          <div className="mt-3 space-y-2 text-sm text-muted-foreground">
            <p className="flex items-center justify-center gap-2">
              <Mail className="h-4 w-4" />
              {profile.email}
            </p>
            {memberSince && (
              <p className="flex items-center justify-center gap-2">
                <Calendar className="h-4 w-4" />
                Klyro member since {memberSince}
              </p>
            )}
          </div>
        </section>

        <section className="grid grid-cols-1 gap-4 sm:grid-cols-3" aria-label="Statistics">
          {statCards.map(({ icon: Icon, label, value }) => (
            <div key={label} className="k-card p-5">
              <Icon className="mb-3 h-5 w-5 text-brand" />
              <p className="text-2xl font-semibold">{value}</p>
              <p className="mt-1 text-sm text-muted-foreground">{label}</p>
            </div>
          ))}
        </section>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <section className="k-card flex items-center justify-between p-5">
          <div className="flex items-center gap-3">
            <FileText className="h-5 w-5 text-brand" />
            <h2 className="font-semibold">Resume</h2>
          </div>
          <StatusPill ok={resumeUploaded} yes="Uploaded" no="Not uploaded" />
        </section>

        <section className="k-card flex items-center justify-between p-5">
          <div className="flex items-center gap-3">
            <Briefcase className="h-5 w-5 text-brand" />
            <h2 className="font-semibold">Job description</h2>
          </div>
          <StatusPill ok={jobUploaded} yes="Saved" no="Not added" />
        </section>
      </div>
    </main>
  );
}
