"use client";

import { useCallback, useEffect, useState } from "react";
import { Briefcase, CheckCircle2 } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/lib/errors";
import { uploadJobDescription, getMyJobs } from "@/services/job";

interface JobCardProps {
  setJobId: (id: string) => void;
}

interface StoredJob {
  _id: string;
  title: string;
  company: string;
  jd_text: string;
}

export default function JobCard({ setJobId }: JobCardProps) {
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [jdText, setJdText] = useState("");
  const [savedJob, setSavedJob] = useState<StoredJob | null>(null);
  const [loading, setLoading] = useState(false);

  const applyJob = useCallback(
    (job: StoredJob) => {
      setJobId(job._id);
      setTitle(job.title);
      setCompany(job.company);
      setJdText(job.jd_text);
      setSavedJob(job);
    },
    [setJobId],
  );

  useEffect(() => {
    let cancelled = false;
    // Jobs are returned newest first.
    getMyJobs()
      .then((jobs: StoredJob[]) => {
        if (!cancelled && jobs.length) applyJob(jobs[0]);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [applyJob]);

  const dirty =
    !savedJob || savedJob.title !== title || savedJob.company !== company || savedJob.jd_text !== jdText;

  const handleSubmit = async () => {
    if (!title.trim() || !company.trim() || !jdText.trim()) {
      toast.error("Please fill in all fields.");
      return;
    }
    try {
      setLoading(true);
      const response = await uploadJobDescription({ title, company, jd_text: jdText });
      applyJob({ _id: response.job_id, title, company, jd_text: jdText });
      toast.success("Job description saved.");
    } catch (error: unknown) {
      toast.error(getErrorMessage(error, "Failed to save."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="k-card p-6" aria-labelledby="job-heading">
      <div className="mb-5 flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-2.5">
          <Briefcase className="h-5 w-5 text-brand" />
        </div>
        <div>
          <h2 id="job-heading" className="text-lg font-semibold">
            Target role
          </h2>
          <p className="text-sm text-muted-foreground">Paste the job description you&apos;re preparing for.</p>
        </div>
      </div>

      <div className="space-y-3">
        <div className="grid gap-3 sm:grid-cols-2">
          <input
            aria-label="Job title"
            placeholder="Job title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="k-input"
          />
          <input
            aria-label="Company"
            placeholder="Company"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            className="k-input"
          />
        </div>
        <textarea
          aria-label="Job description"
          rows={4}
          placeholder="Paste the job description…"
          value={jdText}
          onChange={(e) => setJdText(e.target.value)}
          className="k-input resize-y"
        />

        {savedJob && !dirty && (
          <p className="flex items-center gap-1.5 text-sm text-success">
            <CheckCircle2 className="h-4 w-4" /> Saved
          </p>
        )}

        <Button className="h-10 w-full" onClick={handleSubmit} disabled={loading || !dirty}>
          {loading ? "Saving…" : savedJob ? "Save changes" : "Save job description"}
        </Button>
      </div>
    </section>
  );
}
