"use client";

import { useState, useEffect } from "react";
import { Briefcase } from "lucide-react";
import { Button } from "@/components/ui/button";
import { uploadJobDescription, getMyJobs } from "@/services/job";
import { toast } from "sonner";

interface JobCardProps {
  setJobId: React.Dispatch<React.SetStateAction<string>>;
}

export default function JobCard({ setJobId }: JobCardProps) {
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [jdText, setJdText] = useState("");
  const [uploaded, setUploaded] = useState(false);
  const [loading, setLoading] = useState(false);

  const loadJob = async () => {
    try {
      const jobs = await getMyJobs();
      if (!jobs.length) return;

      const latest = jobs[0];
      setJobId(latest._id);
      setTitle(latest.title);
      setCompany(latest.company);
      setJdText(latest.jd_text);

      setUploaded(true);
    } catch {
      // No jobs uploaded yet
    }
  };

  useEffect(() => {
    loadJob();
  }, []);

  const handleSubmit = async () => {
    if (!title || !company || !jdText) {
      toast.error("Please fill all fields.");
      return;
    }

    try {
      setLoading(true);

      const response = await uploadJobDescription({
        title,
        company,
        jd_text: jdText,
      });

      setJobId(response.job_id);
      setUploaded(true);
      await loadJob();
      toast.success("Job Description saved.");
    } catch (error: any) {
      toast.error(error?.response?.data?.detail ?? "Failed to save.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-2xl border border-border bg-card p-6">
      <div className="mb-6 flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-3">
          <Briefcase className="h-6 w-6 text-primary" />
        </div>

        <div>
          <h2 className="text-lg font-semibold">Job Description</h2>

          <p className="text-sm text-muted-foreground">
            Paste the target job description.
          </p>
        </div>
      </div>

      <div className="space-y-4">
        <input
          placeholder="Job Title"
          className="w-full rounded-xl border border-border bg-background p-3 outline-none"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />

        <input
          placeholder="Company"
          className="w-full rounded-xl border border-border bg-background p-3 outline-none"
          value={company}
          onChange={(e) => setCompany(e.target.value)}
        />

        <textarea
          rows={3}
          placeholder="Paste Job Description..."
          className="w-full resize-none rounded-xl border border-border bg-background p-3 outline-none"
          value={jdText}
          onChange={(e) => setJdText(e.target.value)}
        />
        {uploaded && (
          <div className="rounded-xl bg-green-500/10 p-3 text-sm text-green-600">
            ✓ Job Description Saved
          </div>
        )}

        <Button
          className="w-full text-white"
          onClick={handleSubmit}
          disabled={loading}
        >
          {loading
            ? "Saving..."
            : uploaded
              ? "Update Job Description"
              : "Save Job Description"}
        </Button>
      </div>
    </div>
  );
}
