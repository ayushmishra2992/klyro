"use client";

import { useState, useEffect } from "react";
import OverallScore from "@/components/report/OverallScore";
import StrengthsCard from "@/components/report/StrengthsCard";
import ImprovementCard from "@/components/report/ImprovementCard";
import ReportActions from "@/components/report/ReportActions";
import { motion } from "framer-motion";
import { generateInterviewPDF } from "@/lib/generateReport";
import { useParams } from "next/navigation";
import { getReport } from "@/services/report";

export default function ReportPage() {
  const params = useParams();
  const interviewId = params.id as string;
  const [loading, setLoading] = useState(true);
  const [report, setReport] = useState<any>(null);

  useEffect(() => {
    loadReport();
  }, []);

  const loadReport = async () => {
    try {
      const data = await getReport(interviewId);

      setReport(data);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        Loading report...
      </div>
    );
  }

  if (!report) return null;

  return (
    <main className="min-h-screen bg-background">
      <div className="mx-auto max-w-7xl space-y-8 p-8">
        {/* Header */}

        <div className="rounded-3xl border border-border bg-card p-10 shadow-sm">
          <h1 className="text-4xl font-bold">Interview Completed</h1>

          <p className="mt-3 text-lg text-muted-foreground">
            Your interview has been successfully completed. Below is a detailed
            AI-generated performance analysis based on your responses.
          </p>
        </div>

        {/* AI Feedback */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.15 }}
        >
          <div className="rounded-3xl border border-border bg-card p-8 shadow-sm">
            <h2 className="text-2xl font-semibold">AI Overall Feedback</h2>

            <p className="mt-6 leading-8 text-muted-foreground">
              {report.final_feedback}
            </p>
          </div>
        </motion.div>
        {/* Score */}

        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <OverallScore score={report.overall_score} />
        </motion.div>

        {/* Skills */}

        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <div className="rounded-3xl border border-border bg-card p-8">
            <h2 className="text-2xl font-semibold">Overall Rating</h2>

            <p className="mt-5 text-3xl font-bold">{report.overall_rating}</p>

            <p className="mt-6 text-muted-foreground">Hiring Recommendation</p>

            <p className="text-xl font-semibold text-primary">
              {report.hiring_recommendation}
            </p>
          </div>
        </motion.div>

        {/* Strength + Improvement */}

        <div className="grid gap-6 lg:grid-cols-2">
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
          >
            <StrengthsCard strengths={report.strengths} />
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 40 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.8 }}
          >
            <ImprovementCard improvements={report.improvement_areas} />
          </motion.div>
        </div>

        {/* Statistics */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.8 }}
        >
          <div className="rounded-3xl border border-border bg-card p-8 shadow-sm">
            <h2 className="mb-8 text-2xl font-semibold">
              Interview Statistics
            </h2>

            <div className="grid gap-6 md:grid-cols-3">
              <div className="rounded-2xl bg-secondary dark:bg-secondary/20 p-8 text-center">
                <h3 className="text-5xl font-bold">{report.total_questions}</h3>

                <p className="mt-3 text-muted-foreground">Questions Asked</p>
              </div>

              <div className="rounded-2xl bg-secondary dark:bg-secondary/20 p-8 text-center">
                <h3 className="text-5xl font-bold">{report.duration}</h3>

                <p className="mt-3 text-muted-foreground">Interview Duration</p>
              </div>

              <div className="rounded-2xl bg-secondary dark:bg-secondary/20 p-8 text-center">
                <h3 className="text-5xl font-bold">
                  {Math.round(report.overall_score / report.total_questions)}
                </h3>

                <p className="mt-3 text-muted-foreground">
                  Average Score / Question
                </p>
              </div>
            </div>
          </div>
        </motion.div>

        {/* Buttons */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.2 }}
        >
          <ReportActions onDownload={() => generateInterviewPDF(report)} />
        </motion.div>
      </div>
    </main>
  );
}
