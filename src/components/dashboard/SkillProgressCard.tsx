"use client";

import Link from "next/link";
import { ArrowRight, LineChart } from "lucide-react";

import SkillList from "@/components/skills/SkillList";
import type { SkillProfile } from "@/types/skills";

interface Props {
  profile: SkillProfile | null;
  loading?: boolean;
}

export default function SkillProgressCard({ profile, loading }: Props) {
  const skills = profile?.skills ?? [];
  // Show the weakest few and the strongest one so progress is visible both ways.
  const preview = skills.length <= 5 ? skills : [...skills.slice(0, 4), skills[skills.length - 1]];

  return (
    <section className="k-card p-6" aria-labelledby="skill-progress-heading">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-primary/10 p-2.5">
            <LineChart className="h-5 w-5 text-brand" />
          </div>
          <div>
            <h2 id="skill-progress-heading" className="text-lg font-semibold">
              Skill progress
            </h2>
            <p className="text-sm text-muted-foreground">Score out of 100, recent interviews weighted more.</p>
          </div>
        </div>
        {skills.length > 0 && (
          <Link href="/dashboard/skills" className="inline-flex items-center gap-1 text-sm font-medium text-brand hover:underline">
            All skills <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>

      {loading ? (
        <div className="mt-6 h-32 animate-pulse rounded-xl bg-secondary" />
      ) : skills.length === 0 ? (
        <div className="mt-6 rounded-xl border border-dashed border-border bg-secondary p-6 text-center text-sm text-muted-foreground">
          Complete an interview to start your skill profile.
        </div>
      ) : (
        <div className="mt-3">
          <SkillList skills={preview} />
        </div>
      )}
    </section>
  );
}
