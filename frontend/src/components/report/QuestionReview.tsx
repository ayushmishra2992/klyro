import { ChevronDown } from "lucide-react";

import ScoreBar from "@/components/charts/ScoreBar";
import CommunicationPanel from "@/components/report/CommunicationPanel";
import type { ReportQuestion, Rubric } from "@/types/interview";

const RUBRIC_LABELS: Record<keyof Rubric, string> = {
  correctness: "Correctness",
  completeness: "Completeness",
  reasoning: "Reasoning",
  examples: "Examples",
  tradeoffs: "Trade-offs",
  situation: "Situation",
  task: "Task",
  action: "Action",
  result: "Result",
};

const KIND_LABEL: Record<string, string> = {
  follow_up: "Follow-up",
  project_defense: "Project deep-dive",
};

function List({ title, items }: { title: string; items?: string[] }) {
  if (!items?.length) return null;
  return (
    <div>
      <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{title}</h4>
      <ul className="mt-1.5 list-disc space-y-1 pl-5 text-sm leading-6">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function QuestionItem({ q }: { q: ReportQuestion }) {
  const ev = q.evaluation;
  const rubricEntries = Object.entries(ev?.rubric ?? {}).filter(([, v]) => typeof v === "number") as [
    keyof Rubric,
    number,
  ][];
  const kind = q.kind ? KIND_LABEL[q.kind] : undefined;

  return (
    <details className="group rounded-xl border border-border bg-card open:bg-surface">
      <summary className="flex cursor-pointer list-none items-start justify-between gap-4 p-4 [&::-webkit-details-marker]:hidden">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span>Q{q.question_number}</span>
            {q.skill && <span className="k-chip py-0.5">{q.skill}</span>}
            {kind && <span className="k-chip border-primary/40 py-0.5 text-brand">{kind}</span>}
            {ev?.question_type === "behavioral" && <span className="k-chip py-0.5">Behavioral · STAR</span>}
          </div>
          <p className="mt-2 font-medium leading-6">{q.question}</p>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          <span className="text-lg font-semibold tabular-nums">{ev ? `${ev.score}/10` : "—"}</span>
          <ChevronDown className="h-4 w-4 transition-transform group-open:rotate-180" aria-hidden />
        </div>
      </summary>

      <div className="space-y-5 border-t border-border p-4">
        {q.rationale && (
          <p className="text-xs text-muted-foreground">
            <span className="font-medium text-foreground">Why this was asked: </span>
            {q.rationale}
          </p>
        )}

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Your answer</h4>
          <p className="mt-1.5 whitespace-pre-line text-sm leading-6">{q.answer || "No answer recorded."}</p>
        </div>

        {ev ? (
          <>
            {(ev.score_explanation || ev.feedback) && (
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Why this score</h4>
                <p className="mt-1.5 text-sm leading-6">{ev.score_explanation || ev.feedback}</p>
                {ev.score_explanation && ev.feedback && (
                  <p className="mt-1 text-sm leading-6 text-muted-foreground">{ev.feedback}</p>
                )}
              </div>
            )}

            {rubricEntries.length > 0 && (
              <div className="grid gap-3 sm:grid-cols-2">
                {rubricEntries.map(([key, value]) => (
                  <ScoreBar key={key} label={RUBRIC_LABELS[key]} value={value} />
                ))}
              </div>
            )}

            <CommunicationPanel evaluation={ev} />

            <div className="grid gap-5 sm:grid-cols-2">
              <List title="Strengths" items={ev.strengths} />
              <List title="Missing concepts" items={ev.missing_points} />
              <List title="Weak reasoning" items={ev.weak_reasoning} />
            </div>

            {(ev.improved_answer || ev.ideal_answer) && (
              <div className="rounded-xl border border-primary/30 bg-primary/5 p-4">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-brand">
                  {ev.improved_answer ? "Improved version of your answer" : "Example answer"}
                </h4>
                <p className="mt-1.5 text-sm leading-6">{ev.improved_answer || ev.ideal_answer}</p>
                {ev.improved_answer && (
                  <p className="mt-2 text-xs text-muted-foreground">
                    Built only from what you said — reorganised and clarified.
                  </p>
                )}
              </div>
            )}

            {(ev.concepts_to_learn?.length || ev.revision_topics?.length) ? (
              <div className="rounded-xl bg-secondary p-4">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Additional concepts to learn
                </h4>
                <p className="mt-1 text-xs text-muted-foreground">
                  Not part of your answer — study these to strengthen it next time.
                </p>
                {ev.concepts_to_learn?.length ? (
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                    {ev.concepts_to_learn.map((c) => (
                      <li key={c}>{c}</li>
                    ))}
                  </ul>
                ) : null}
                {ev.revision_topics?.length ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {ev.revision_topics.map((t) => (
                      <span key={t} className="k-chip bg-card">
                        {t}
                      </span>
                    ))}
                  </div>
                ) : null}
              </div>
            ) : null}
          </>
        ) : (
          <p className="text-sm text-muted-foreground">This answer was not evaluated.</p>
        )}
      </div>
    </details>
  );
}

export default function QuestionReview({ questions }: { questions: ReportQuestion[] }) {
  if (!questions.length) return null;
  return (
    <section aria-labelledby="question-review-heading" className="space-y-3">
      <div>
        <h2 id="question-review-heading" className="text-lg font-semibold">
          Question by question
        </h2>
        <p className="text-sm text-muted-foreground">Open a question to see the score breakdown and an improved answer.</p>
      </div>
      {questions.map((q) => (
        <QuestionItem key={q.question_number} q={q} />
      ))}
    </section>
  );
}
