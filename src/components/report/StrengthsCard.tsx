import { CheckCircle2 } from "lucide-react";

export default function StrengthsCard({ strengths }: { strengths: string[] }) {
  return (
    <section className="k-card p-6" aria-labelledby="strengths-heading">
      <h2 id="strengths-heading" className="text-lg font-semibold">
        Strengths
      </h2>
      <ul className="mt-4 space-y-3">
        {strengths.map((item) => (
          <li key={item} className="flex items-start gap-3 text-sm leading-6">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" aria-hidden />
            {item}
          </li>
        ))}
      </ul>
    </section>
  );
}
