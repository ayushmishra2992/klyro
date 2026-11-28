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
  getSkillGap,
} from "@/services/analysis";
import { getErrorMessage } from "@/lib/errors";
import {
  INTERVIEW_MODES,
  type InterviewFocus,
  type InterviewMode,
  type InterviewPreview,
  type SkillGap,
} from "@/types/interview";
import { cn } from "@/lib/utils";

interface AnalyzeSectionProps {
  resumeId: string;
  jobId: string;
  setInterviewPreview: (preview: InterviewPreview) => void;
  onGapChange: (gap: SkillGap | null) => void;
}

export default function AnalyzeSection({
  resumeId,
  jobId,
  setInterviewPreview,
  onGapChange,
}: AnalyzeSectionProps) {
  const [loading, setLoading] = useState(false);
  const [gap, setGap] = useState<SkillGap | null>(null);
  const [mode, setMode] = useState<InterviewMode>("technical");
  const [focus, setFocus] = useState<InterviewFocus>("general");

  // Load the latest skill gap for this job from the server (per user/job),
  // instead of a browser cache shared between accounts.
  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    getSkillGap(jobId)
      .then((data: SkillGap | null) => {
        if (cancelled) return;
        setGap(data);
        onGapChange(data);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [jobId, onGapChange]);

  const handleAnalyze = async () => {
    if (!resumeId || !jobId) {
      toast.error("Upload your resume and job description first.");
      return;
    }

    try {
      setLoading(true);

      await Promise.all([analyzeResume(), analyzeJob(jobId)]);

      const result: SkillGap = await analyzeSkillGap(jobId, resumeId);
      setGap(result);
      onGapChange(result);

      const interview: InterviewPreview = await createInterview(jobId, { mode, focus });
      setInterviewPreview(interview);

      toast.success("Interview generated.");
    } catch (error: unknown) {
      toast.error(getErrorMessage(error, "Analysis failed."));
    } finally {
      setLoading(false);
    }
  };

  const missingSkills = gap?.missing_skills ?? [];

  return (
    <section className="k-card p-6">
      <div className="mb-5 flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-2.5">
          <Target className="h-5 w-5 text-brand" />
        </div>

        <div>
          <h2 className="text-lg font-semibold">Analyze and generate</h2>
          <p className="text-sm text-muted-foreground">
            Compare your resume with the role, then generate a tailored interview.
          </p>
        </div>
      </div>

      <fieldset className="mb-4">
        <legend className="mb-2 text-sm font-medium">Interviewer style</legend>
        <div className="grid grid-cols-2 gap-2" role="radiogroup" aria-label="Interviewer style">
          {INTERVIEW_MODES.map((option) => (
            <button
              key={option.value}
              type="button"
              role="radio"
              aria-checked={mode === option.value}
              onClick={() => setMode(option.value)}
              className={cn(
                "rounded-xl border p-3 text-left transition-colors",
                mode === option.value
                  ? "border-primary bg-primary/10"
                  : "border-border hover:bg-secondary",
              )}
            >
              <span className="block text-sm font-medium">{option.label}</span>
              <span className="mt-0.5 block text-xs leading-5 text-muted-foreground">
                {option.description}
              </span>
            </button>
          ))}
        </div>
      </fieldset>

      <label className="mb-5 flex items-start gap-3 text-sm">
        <input
          type="checkbox"
          className="mt-0.5 h-4 w-4 accent-primary"
          checked={focus === "projects"}
          onChange={(e) => setFocus(e.target.checked ? "projects" : "general")}
        />
        <span>
          <span className="font-medium">Project deep-dive</span>
          <span className="block text-muted-foreground">
            Start with questions about the projects on your resume.
          </span>
        </span>
      </label>

      <Button
        className="mb-6 h-10 w-full"
        onClick={handleAnalyze}
        disabled={loading}
      >
        {loading ? "Analyzing and generating…" : "Analyze & generate interview"}
      </Button>

      <div className="grid grid-cols-2 gap-4">
        <div className="rounded-xl bg-secondary p-4">
          <p className="text-sm text-muted-foreground">Matched skills</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{gap?.matched_skills?.length ?? 0}</p>
        </div>

        <div className="rounded-xl bg-secondary p-4">
          <p className="text-sm text-muted-foreground">Missing skills</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{gap?.missing_skills?.length ?? 0}</p>
        </div>
      </div>

      <div className="mt-6">
        <p className="mb-3 font-semibold">Missing Skills</p>

        {missingSkills.length === 0 ? (
          <div className="rounded-xl border border-dashed border-border bg-secondary p-5 text-center">
            <p className="text-sm text-muted-foreground">
              {gap ? "No missing skills found." : "No analysis generated yet."}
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
    </section>
  );
}
