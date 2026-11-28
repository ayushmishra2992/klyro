import { CircleAlert } from "lucide-react";

export default function ImprovementCard({ improvements }: { improvements: string[] }) {
  return (
    <section className="k-card p-6" aria-labelledby="improvements-heading">
      <h2 id="improvements-heading" className="text-lg font-semibold">
        Areas for improvement
      </h2>
      <ul className="mt-4 space-y-3">
        {improvements.map((item) => (
          <li key={item} className="flex items-start gap-3 text-sm leading-6">
            <CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden />
            {item}
          </li>
        ))}
      </ul>
    </section>
  );
}
