"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Target } from "lucide-react";
import { createInterview } from "@/services/interview";
import { toast } from "sonner";

import {
  analyzeResume,
  analyzeJob,
  analyzeSkillGap,
} from "@/services/analysis";

interface AnalyzeSectionProps {
  resumeId: string;
  jobId: string;
  userId: string;
  setInterviewPreview: React.Dispatch<React.SetStateAction<any>>;
  setReadiness: React.Dispatch<React.SetStateAction<number>>;
}

export default function AnalyzeSection({
  resumeId,
  jobId,
  userId,
  setInterviewPreview,
  setReadiness,
}: AnalyzeSectionProps) {
  const [loading, setLoading] = useState(false);
  const [jobMatch, setJobMatch] = useState(0);
  const [missingSkills, setMissingSkills] = useState<string[]>([]);
  const [matchedSkillsCount, setMatchedSkillsCount] = useState(0);

 

  useEffect(() => {
    const saved = localStorage.getItem("skill-gap");

    if (!saved) return;
    const gap = JSON.parse(saved);
    setJobMatch(gap.match_score ?? 0);
    setReadiness(gap.match_score ?? 0);
    setMatchedSkillsCount(gap.matched_skills?.length ?? 0);
    setMissingSkills(gap.missing_skills ?? []);
  }, []);

  const handleAnalyze = async () => {
    if (!resumeId || !jobId) {
      toast.error("Upload Resume & Job first.");
      return;
    }

    try {
      setLoading(true);

      const [resume, job] = await Promise.all([
        analyzeResume(),
        analyzeJob(jobId),
      ]);
      

      const gap = await analyzeSkillGap(jobId, resumeId, userId);
      localStorage.setItem("skill-gap", JSON.stringify(gap));

      
      setJobMatch(gap.match_score ?? 0);
      setReadiness(gap.match_score ?? 0);
      setMissingSkills(gap.missing_skills ?? []);
      setMatchedSkillsCount(gap.matched_skills?.length ?? 0);
      const interview = await createInterview(jobId, userId);
      setInterviewPreview(interview);

      toast.success("Interview Generated.");
    } catch (error: any) {
      toast.error(error?.response?.data?.detail ?? "Analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-2xl border border-border bg-card p-6">
      <div className="mb-5 flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-3">
          <Target className="h-6 w-6 text-primary" />
        </div>

        <div>
          <h2 className="text-lg font-semibold">Analyze Resume & Job</h2>

          <p className="text-sm text-muted-foreground">
            Generate AI-powered resume analysis and identify skill gaps.
          </p>
        </div>
      </div>

      <Button
        className="mb-6 w-full text-white"
        onClick={handleAnalyze}
        disabled={loading}
      >
        {loading ? "Analyzing..." : "Analyze"}
      </Button>

      <div className="grid grid-cols-2 gap-4">
        <div className="rounded-xl bg-secondary dark:bg-secondary/20 p-4">
          <p className="text-sm text-muted-foreground">Matched Skills</p>

          <h3 className="mt-2 text-3xl font-bold ">{matchedSkillsCount}</h3>
        </div>

        <div className="rounded-xl bg-secondary p-4 dark:bg-secondary/20">
          <p className="text-sm text-muted-foreground ">Job Match</p>

          <h3 className="mt-2 text-3xl font-bold">{jobMatch}</h3>
        </div>
      </div>

      <div className="mt-6">
        <p className="mb-3 font-semibold">Missing Skills</p>

        {missingSkills.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border p-5 text-center bg-secondary dark:bg-secondary/20">
            <p className="text-sm text-muted-foreground">
              No analysis generated yet.
            </p>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {missingSkills.map((skill) => (
              <span
                key={skill}
                className="rounded-full bg-primary/10 px-3 py-2 text-sm font-medium"
              >
                {skill}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
