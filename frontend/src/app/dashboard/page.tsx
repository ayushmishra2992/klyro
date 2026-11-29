"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import AnalyzeSection from "@/components/dashboard/AnalyzeSection";
import InterviewSection from "@/components/dashboard/InterviewSection";
import JobCard from "@/components/dashboard/JobCard";
import ReadinessGauge from "@/components/dashboard/ReadinessGauge";
import RecentInterviewsCard from "@/components/dashboard/RecentInterviewsCard";
import RecommendationsCard from "@/components/dashboard/RecommendationsCard";
import RoadmapCard from "@/components/dashboard/RoadmapCard";
import ResumeCard from "@/components/dashboard/ResumeCard";
import SkillProgressCard from "@/components/dashboard/SkillProgressCard";
import InterviewReadinessModal from "@/components/interview/InterviewReadinessModal";
import { averageScore, bestScore } from "@/lib/stats";
import { useAuth } from "@/providers/AuthProvider";
import { getMyInterviews } from "@/services/interview";
import { getSkillProfile, getSkillRecommendations } from "@/services/skills";
import type { InterviewHistoryItem, InterviewPreview, SkillGap } from "@/types/interview";
import type { SkillProfile, SkillRecommendation } from "@/types/skills";

function toPreview(item: InterviewHistoryItem): InterviewPreview {
  return {
    interview_id: item.interview_id,
    interview_title: item.title,
    difficulty: item.difficulty,
    total_questions: item.questions,
    estimated_duration: item.duration,
    categories: item.categories,
    instructions: item.instructions,
    status: item.status,
    mode: item.mode,
  };
}

export default function DashboardPage() {
  const router = useRouter();
  const { user } = useAuth();

  const [resumeId, setResumeId] = useState("");
  const [jobId, setJobId] = useState("");
  const [interviewPreview, setInterviewPreview] = useState<InterviewPreview | null>(null);
  const [openReadiness, setOpenReadiness] = useState(false);
  const [gap, setGap] = useState<SkillGap | null>(null);
  const [history, setHistory] = useState<InterviewHistoryItem[]>([]);
  const [profile, setProfile] = useState<SkillProfile | null>(null);
  const [recs, setRecs] = useState<SkillRecommendation[]>([]);
  const [insightsLoading, setInsightsLoading] = useState(true);

  const onGapChange = useCallback((value: SkillGap | null) => setGap(value), []);

  useEffect(() => {
    let cancelled = false;
    getMyInterviews()
      .then((items: InterviewHistoryItem[]) => {
        if (cancelled) return;
        setHistory(items);
        if (items.length) setInterviewPreview(toPreview(items[0]));
      })
      .catch(() => undefined);

    Promise.all([getSkillProfile(), getSkillRecommendations()])
      .then(([p, r]) => {
        if (cancelled) return;
        setProfile(p);
        setRecs(r);
      })
      .catch(() => undefined)
      .finally(() => {
        if (!cancelled) setInsightsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const firstName = user?.name?.split(" ")[0];
  const stats = [
    { label: "Completed interviews", value: history.filter((i) => i.status === "completed").length },
    { label: "Average score", value: averageScore(history) },
    { label: "Best score", value: bestScore(history) },
    { label: "Skills tracked", value: profile?.skills.length ?? 0 },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">
          Welcome back{firstName ? `, ${firstName}` : ""}
        </h1>
        <p className="mt-1 text-muted-foreground">Here&apos;s where your preparation stands.</p>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="k-card p-4">
            <p className="text-2xl font-semibold tabular-nums">{s.value}</p>
            <p className="text-sm text-muted-foreground">{s.label}</p>
          </div>
        ))}
      </div>

      <h2 className="sr-only">Preparation</h2>
      <div className="grid gap-6 lg:grid-cols-2">
        <ResumeCard setResumeId={setResumeId} />
        <JobCard setJobId={setJobId} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <AnalyzeSection
          resumeId={resumeId}
          jobId={jobId}
          setInterviewPreview={setInterviewPreview}
          onGapChange={onGapChange}
        />
        <div className="space-y-6">
          <InterviewSection
            interviewPreview={interviewPreview}
            onStart={() => {
              if (!interviewPreview) return;
              if (interviewPreview.status === "completed") {
                router.push(`/dashboard/report/${interviewPreview.interview_id}`);
                return;
              }
              setOpenReadiness(true);
            }}
          />
          <ReadinessGauge
            value={gap?.match_score ?? 0}
            matched={gap?.matched_skills?.length}
            required={gap ? gap.matched_skills.length + gap.missing_skills.length : undefined}
          />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <SkillProgressCard profile={profile} loading={insightsLoading} />
        <RecommendationsCard recommendations={recs} loading={insightsLoading} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <RoadmapCard jobId={jobId} />
        <RecentInterviewsCard interviews={history} />
      </div>

      <InterviewReadinessModal
        open={openReadiness}
        onOpenChange={setOpenReadiness}
        interviewId={interviewPreview?.interview_id ?? ""}
        status={interviewPreview?.status ?? "created"}
      />
    </div>
  );
}
