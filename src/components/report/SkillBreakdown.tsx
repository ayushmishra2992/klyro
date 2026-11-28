import ScoreBar from "@/components/charts/ScoreBar";
import type { SkillScore } from "@/types/interview";

/** Average score per topic, so a follow-up doesn't list a topic twice. */
export function averageByTopic(skills: SkillScore[]): SkillScore[] {
  const order: string[] = [];
  const totals = new Map<string, { sum: number; count: number }>();
  for (const { name, score } of skills) {
    const entry = totals.get(name);
    if (entry) {
      entry.sum += score;
      entry.count += 1;
    } else {
      order.push(name);
      totals.set(name, { sum: score, count: 1 });
    }
  }
  return order.map((name) => {
    const { sum, count } = totals.get(name)!;
    return { name, score: Math.round(sum / count) };
  });
}

/** Score per question topic (0-100). One series, values printed as text. */
export default function SkillBreakdown({ skills }: { skills: SkillScore[] }) {
  const topics = averageByTopic(skills);
  if (!topics.length) return null;
  return (
    <section className="k-card p-6" aria-labelledby="skill-breakdown-heading">
      <h2 id="skill-breakdown-heading" className="text-lg font-semibold">
        Score by topic
      </h2>
      <p className="text-sm text-muted-foreground">Averaged across follow-up questions on the same topic.</p>
      <div className="mt-4 space-y-3">
        {topics.map((skill) => (
          <ScoreBar key={skill.name} label={skill.name} value={skill.score} max={100} />
        ))}
      </div>
    </section>
  );
}
