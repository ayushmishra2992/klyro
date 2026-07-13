"use client";

import {
  User,
  Mail,
  Calendar,
  Trophy,
  Target,
  Clock,
  BadgeCheck,
  FileText,
  Briefcase,
} from "lucide-react";
import { useEffect, useState } from "react";
import { getCurrentUser } from "@/services/auth";
import { getDashboardStats } from "@/services/interview";
import { getMyResume } from "@/services/resume";
import { getMyJobs } from "@/services/job";

export default function ProfilePage() {
  const [profile, setProfile] = useState<any>(null);

  const [stats, setStats] = useState({
    total_interviews: 0,
    average_score: 0,
    best_score: 0,
  });

  const [resumeUploaded, setResumeUploaded] = useState(false);

  const [jobUploaded, setJobUploaded] = useState(false);

  const [loading, setLoading] = useState(true);

  const loadProfile = async () => {
    try {
      const [user, dashboard] = await Promise.all([
        getCurrentUser(),
        getDashboardStats(),
      ]);

      setProfile(user);

      setStats(dashboard);

      try {
        await getMyResume();
        setResumeUploaded(true);
      } catch {}

      try {
        const jobs = await getMyJobs();

        if (jobs.length) {
          setJobUploaded(true);
        }
      } catch {}
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        Loading...
      </div>
    );
  }

  if (!profile) return null;

  return (
    <main className="mx-auto max-w-6xl space-y-8">
      {/* Header */}

      <div>
        <h1 className="text-4xl font-bold">Profile</h1>

        <p className="text-muted-foreground">
          Manage your account and interview progress.
        </p>
      </div>

      {/* Profile Card */}

      {/* <div className="rounded-3xl border border-border bg-card p-10">
        <div className="flex items-center gap-6">
          <div className="h-24 w-24 rounded-full bg-primary flex items-center justify-center text-4xl font-bold text-white">
            S
          </div>

          <div>
            <h2 className="text-3xl font-bold">{profile.name}</h2>

            <p className="mt-2 flex items-center gap-2 text-muted-foreground">
              <Mail className="h-4 w-4" />
              {profile.email}
            </p>

            <p className="mt-2 flex items-center gap-2 text-muted-foreground">
              <Calendar className="h-4 w-4" />
              Joined {profile.joined}
            </p>
          </div>
        </div>
      </div> */}

      <div className="grid gap-6 lg:grid-cols-[1fr_1.3fr]">
        {/* Left Profile */}

        <div className="rounded-3xl border border-border bg-card p-8">
          <div className="flex flex-col items-center text-center">
            <div className="flex h-20 w-20 items-center justify-center rounded-full bg-primary text-3xl font-bold text-white">
              {profile.name.charAt(0).toUpperCase()}
            </div>

            <h2 className="mt-5 text-2xl font-bold">{profile.name}</h2>

            <div className="mt-4 space-y-3 text-sm text-muted-foreground">
              <div className="flex items-center justify-center gap-2">
                <Mail className="h-4 w-4" />
                {profile.email}
              </div>

              <div className="flex items-center justify-center gap-2">
                <Calendar className="h-4 w-4" />
                Joined with NextRound AI
              </div>
            </div>
          </div>
        </div>

        {/* Right Stats */}

        <div className="grid grid-cols-2 gap-5">
          <div className="rounded-3xl border border-border bg-card p-6">
            <Trophy className="mb-3 h-7 w-7 text-primary" />
            <p className="text-4xl font-bold">{stats.total_interviews}</p>
            <p className="mt-2 text-sm text-muted-foreground">Interviews</p>
          </div>

          <div className="rounded-3xl border border-border bg-card p-6">
            <Target className="mb-3 h-7 w-7 text-primary" />
            <p className="text-4xl font-bold">{stats.average_score}%</p>
            <p className="mt-2 text-sm text-muted-foreground">Average Score</p>
          </div>

          <div className="rounded-3xl border border-border bg-card p-6">
            <BadgeCheck className="mb-3 h-7 w-7 text-primary" />
            <p className="text-4xl font-bold">{stats.best_score}</p>
            <p className="mt-2 text-sm text-muted-foreground">Best Score</p>
          </div>

          <div className="rounded-3xl border border-border bg-card p-6">
            <Clock className="mb-3 h-7 w-7 text-primary" />
            <p className="text-4xl font-bold">
              {Math.round(stats.total_interviews * 0.1 * 10) / 10}
            </p>
            <p className="mt-2 text-sm text-muted-foreground">Practice Hours</p>
          </div>
        </div>
      </div>

      {/* Statistics */}

      {/* <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-3xl border border-border bg-card p-6">
          <Trophy className="mb-4 h-8 w-8 text-primary" />

          <h3 className="text-4xl font-bold">{profile.interviews}</h3>

          <p className="mt-2 text-muted-foreground">Interviews</p>
        </div>

        <div className="rounded-3xl border border-border bg-card p-6">
          <Target className="mb-4 h-8 w-8 text-primary" />

          <h3 className="text-4xl font-bold">{profile.average}%</h3>

          <p className="mt-2 text-muted-foreground">Average Score</p>
        </div>

        <div className="rounded-3xl border border-border bg-card p-6">
          <BadgeCheck className="mb-4 h-8 w-8 text-primary" />

          <h3 className="text-4xl font-bold">{profile.best}</h3>

          <p className="mt-2 text-muted-foreground">Best Score</p>
        </div>

        <div className="rounded-3xl border border-border bg-card p-6">
          <Clock className="mb-4 h-8 w-8 text-primary" />

          <h3 className="text-4xl font-bold">{profile.hours}</h3>

          <p className="mt-2 text-muted-foreground">Practice Hours</p>
        </div>
      </div> */}

      {/* Status */}

      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-3xl border border-border bg-card p-8">
          <div className="flex items-center gap-3">
            <FileText className="text-primary" />

            <h2 className="text-xl font-semibold">Resume</h2>
          </div>

          <div className="mt-6 flex items-center justify-between">
            <span className="text-muted-foreground">Upload Status</span>

            <span
              className={`rounded-full px-3 py-1 text-sm font-medium ${
                resumeUploaded
                  ? "bg-green-500/15 text-green-600"
                  : "bg-red-500/15 text-red-600"
              }`}
            >
              {resumeUploaded ? "Uploaded" : "Not Uploaded"}
            </span>
          </div>
        </div>

        <div className="rounded-3xl border border-border bg-card p-8">
          <div className="flex items-center gap-3">
            <Briefcase className="text-primary" />

            <h2 className="text-xl font-semibold">Job Description</h2>
          </div>

          <div className="mt-6 flex items-center justify-between">
            <span className="text-muted-foreground">Upload Status</span>

            <span
              className={`rounded-full px-3 py-1 text-sm font-medium ${
                jobUploaded
                  ? "bg-green-500/15 text-green-600"
                  : "bg-red-500/15 text-red-600"
              }`}
            >
              {jobUploaded ? "Uploaded" : "Not Uploaded"}
            </span>
          </div>
        </div>

        {/* <div className="rounded-3xl border border-border bg-card p-8">
          <div className="flex items-center gap-3">
           

            <h2 className="text-xl font-semibold"></h2>
          </div>

          <p className="mt-6">
            {profile.jobUploaded ? "✅ Job Uploaded" : "❌ Job Not Uploaded"}
          </p>
        </div> */}
      </div>

      {/* Actions */}
    </main>
  );
}
