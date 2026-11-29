import Link from "next/link";
import { History, Sparkles } from "lucide-react";

import type { InterviewFocus } from "@/types/roadmap";

/**
 * Question Intelligence: what to expect and why. Practice questions are
 * always labelled AI-generated; Klyro does not claim to know any company's
 * real interview questions.
 */
export default function FocusView({ focus }: { focus: InterviewFocus }) {
  if (!focus.topics.length) {
    return <p className="k-card p-6 text-sm text-muted-foreground">No focus topics yet.</p>;
  }

  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Topics most likely to matter for {focus.role ? <strong className="text-foreground">{focus.role}</strong> : "this role"},
        ranked from the job description, your resume and your interview results. Practice questions are AI-generated —
        not real questions from any company.
      </p>

      <ol className="space-y-4">
        {focus.topics.map((t, index) => (
          <li key={t.id} className="k-card p-5">
            <div className="flex items-center gap-3">
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                {index + 1}
              </span>
              <h3 className="font-semibold">{t.title}</h3>
            </div>

            <div className="mt-4 grid gap-4 md:grid-cols-3">
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Why it matters</h4>
                <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm">
                  {t.why.map((e, i) => (
                    <li key={`${e.type}-${i}`}>{e.detail}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  <History className="h-3.5 w-3.5" aria-hidden /> You&apos;ve been asked
                </h4>
                {t.history.length ? (
                  <ul className="mt-1.5 space-y-2 text-sm">
                    {t.history.map((h) => (
                      <li key={`${h.interview_id}-${h.question_number}`}>
                        <Link href={`/dashboard/report/${h.interview_id}`} className="hover:text-brand hover:underline">
                          {h.question}
                        </Link>{" "}
                        <span className="tabular-nums text-muted-foreground">({h.score}/10)</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-1.5 text-sm text-muted-foreground">Not asked in your interviews yet.</p>
                )}
              </div>

              <div>
                <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden /> Practice questions
                </h4>
                <ul className="mt-1.5 space-y-2 text-sm">
                  {t.practice_questions.map((q) => (
                    <li key={q.text}>
                      {q.text}
                      <span className="ml-1.5 text-[11px] text-muted-foreground">
                        {q.source === "ai_generated" ? "AI-generated" : "Verified source"}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
