"use client";

import ResumeCard from "@/components/dashboard/ResumeCard";
import JobCard from "@/components/dashboard/JobCard";
import ReadinessGauge from "@/components/dashboard/ReadinessGauge";
import { useEffect, useState } from "react";
import AnalyzeSection from "@/components/dashboard/AnalyzeSection";
import InterviewSection from "@/components/dashboard/InterviewSection";
import { getMyInterviews, startInterview } from "@/services/interview";
import InterviewReadinessModal from "@/components/interview/InterviewReadinessModal";
import { useRouter } from "next/navigation";
import { useAuth } from "@/providers/AuthProvider";

export default function DashboardPage() {
  const [resumeId, setResumeId] = useState("");
  const [jobId, setJobId] = useState("");
  const [creatingInterview, setCreatingInterview] = useState(false);
  const [interviewPreview, setInterviewPreview] = useState<any>(null);
  const [openReadiness, setOpenReadiness] = useState(false);
  const [readiness, setReadiness] = useState(0);

  const router = useRouter();

  const { user } = useAuth();

  const handleStartInterview = async () => {
    if (!interviewPreview) return;

    try {
      setCreatingInterview(true);

      await startInterview(interviewPreview.interview_id);

      router.push(`/dashboard/interview/${interviewPreview.interview_id}`);
    } finally {
      setCreatingInterview(false);
    }
  };

  const loadInterview = async () => {
    try {
      const interviews = await getMyInterviews();

      if (!interviews.length) return;

      const latest = interviews[0];

      setInterviewPreview({
        interview_id: latest.interview_id,
        interview_title: latest.title,
        difficulty: latest.difficulty,
        total_questions: latest.questions,
        estimated_duration: latest.duration,
        categories: latest.categories,
        instructions: latest.instructions,
        status: latest.status,
      });
    } catch (err) {
      console.error(err);
    }
  };
  console.log(interviewPreview);

  useEffect(() => {
    loadInterview();
  }, []);
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold">Welcome back 👋</h1>

        <p className="text-muted-foreground">
          Prepare for your next interview.
        </p>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <ResumeCard setResumeId={setResumeId} />
        <JobCard setJobId={setJobId} />
        <ReadinessGauge value={readiness} />

        <AnalyzeSection
          resumeId={resumeId}
          jobId={jobId}
          userId={user?.id ?? ""}
          setInterviewPreview={setInterviewPreview}
          setReadiness={setReadiness}
        />

        <InterviewSection
          interviewPreview={interviewPreview}
          loading={creatingInterview}
          onStart={() => {
            if (interviewPreview?.status === "completed") {
              router.push(`/dashboard/report/${interviewPreview.interview_id}`);
              return;
            }

            setOpenReadiness(true);
          }}
        />
        <InterviewReadinessModal
          open={openReadiness}
          onOpenChange={setOpenReadiness}
          interviewId={interviewPreview?.interview_id ?? ""}
          status={interviewPreview?.status ?? "created"}
        />
      </div>
    </div>
  );
}
