import { Bot, FileText, MessageSquareQuote } from "lucide-react";

import type { ProjectClaimSummary } from "@/types/interview";

const STATUS: Record<ProjectClaimSummary["status"], { label: string; className: string }> = {
  confirmed: { label: "Explained with detail", className: "bg-success/15 text-success" },
  needs_clarification: { label: "Worth clarifying", className: "bg-warning/15 text-warning" },
  discussed: { label: "Discussed", className: "bg-secondary text-muted-foreground" },
  unverified: { label: "Not yet discussed", className: "bg-secondary text-muted-foreground" },
};

const ASSESSMENT: Record<string, string> = {
  supported: "Your answer gave specific, consistent detail.",
  partially_supported: "Your answer covered part of this; more specifics would help.",
  needs_clarification: "Your answer stayed general; be ready with concrete details.",
  not_addressed: "Your answer didn't address this directly.",
};

/**
 * Resume claims discussed in the interview, with each piece of information
 * labelled by where it came from: the resume, the candidate's own words, or
 * an AI inference. "Worth clarifying" never means "untrue".
 */
export default function ProjectClaims({ claims }: { claims: ProjectClaimSummary[] }) {
  if (!claims.length) return null;
  return (
    <section className="k-card p-6" aria-labelledby="claims-heading">
      <h2 id="claims-heading" className="text-lg font-semibold">
        Project defense
      </h2>
      <p className="mt-1 text-sm text-muted-foreground">
        How you explained the projects on your resume. Unverified doesn&apos;t mean untrue — it means the interview
        didn&apos;t establish it yet.
      </p>

      <ul className="mt-4 space-y-4">
        {claims.map((c) => {
          const status = STATUS[c.status] ?? STATUS.unverified;
          return (
            <li key={`${c.project}-${c.claim}`} className="rounded-xl border border-border p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-medium">{c.project}</p>
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${status.className}`}>
                  {status.label}
                </span>
              </div>

              <dl className="mt-3 space-y-2.5 text-sm">
                <div className="flex gap-2">
                  <FileText className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
                  <div>
                    <dt className="text-xs font-medium text-muted-foreground">From your resume (unverified)</dt>
                    <dd>{c.claim}</dd>
                  </div>
                </div>

                {c.evidence.length > 0 && (
                  <div className="flex gap-2">
                    <MessageSquareQuote className="mt-0.5 h-4 w-4 shrink-0 text-brand" aria-hidden />
                    <div>
                      <dt className="text-xs font-medium text-muted-foreground">You said in the interview</dt>
                      {c.evidence.map((e) => (
                        <dd key={`${e.question_number}-${e.text}`}>
                          {e.text} <span className="text-xs text-muted-foreground">(Q{e.question_number})</span>
                        </dd>
                      ))}
                    </div>
                  </div>
                )}

                {c.assessment && (
                  <div className="flex gap-2">
                    <Bot className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
                    <div>
                      <dt className="text-xs font-medium text-muted-foreground">AI assessment (inference)</dt>
                      <dd>{ASSESSMENT[c.assessment.label] ?? c.assessment.label}</dd>
                    </div>
                  </div>
                )}
              </dl>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
