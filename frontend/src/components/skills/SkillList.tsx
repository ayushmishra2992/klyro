import { ArrowDownRight, ArrowRight, ArrowUpRight, Clock, Sparkles } from "lucide-react";

import Sparkline from "@/components/charts/Sparkline";
import { cn } from "@/lib/utils";
import type { SkillRecord, SkillTrend } from "@/types/skills";

const TREND: Record<SkillTrend, { label: string; icon: typeof ArrowRight; className: string }> = {
  improving: { label: "Improving", icon: ArrowUpRight, className: "text-success" },
  declining: { label: "Declining", icon: ArrowDownRight, className: "text-warning" },
  stable: { label: "Stable", icon: ArrowRight, className: "text-muted-foreground" },
  new: { label: "New", icon: Sparkles, className: "text-muted-foreground" },
};

export function TrendBadge({ trend }: { trend: SkillTrend }) {
  const { label, icon: Icon, className } = TREND[trend] ?? TREND.new;
  return (
    <span className={cn("inline-flex items-center gap-1 text-xs font-medium", className)}>
      <Icon className="h-3.5 w-3.5" aria-hidden />
      {label}
    </span>
  );
}

function standing(skill: SkillRecord) {
  if (skill.strong) return { label: "Strong", className: "bg-success/15 text-success" };
  if (skill.weak) return { label: "Needs work", className: "bg-warning/15 text-warning" };
  return { label: "Developing", className: "bg-secondary text-muted-foreground" };
}

interface SkillListProps {
  skills: SkillRecord[];
  showGaps?: boolean;
}

export default function SkillList({ skills, showGaps = false }: SkillListProps) {
  return (
    <ul className="divide-y divide-border">
      {skills.map((skill) => {
        const status = standing(skill);
        return (
          <li key={skill.key} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:gap-4">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{skill.name}</span>
                <span className={cn("rounded-full px-2 py-0.5 text-[11px] font-medium", status.className)}>
                  {status.label}
                </span>
                {skill.stale && (
                  <span className="inline-flex items-center gap-1 text-[11px] text-muted-foreground">
                    <Clock className="h-3 w-3" aria-hidden /> Not practiced recently
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-xs text-muted-foreground">
                {skill.assessments} {skill.assessments === 1 ? "assessment" : "assessments"}
              </p>
              {showGaps && skill.recurring_gaps.length > 0 && (
                <p className="mt-1 text-xs text-muted-foreground">
                  <span className="font-medium text-foreground">Repeatedly missed: </span>
                  {skill.recurring_gaps.map((g) => `${g.concept} (×${g.count})`).join(", ")}
                </p>
              )}
            </div>

            <div className="flex items-center gap-4">
              <Sparkline values={skill.history} label={`${skill.name} score history`} />
              <TrendBadge trend={skill.trend} />
              <span className="w-12 text-right text-lg font-semibold tabular-nums">
                {Math.round(skill.rolling_score)}
              </span>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
