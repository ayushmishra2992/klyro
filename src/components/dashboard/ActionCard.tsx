import { ReactNode } from "react";
import { Button } from "@/components/ui/button";

interface ActionCardProps {
  title: string;
  description: string;
  icon: ReactNode;
  buttonText: string;
  disabled?: boolean;
}

export default function ActionCard({
  title,
  description,
  icon,
  buttonText,
  disabled = false,
  
}: ActionCardProps) {
  return (
    <div className="rounded-2xl border border-border bg-card p-6 transition hover:shadow-lg">
      <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-secondary">
        {icon}
      </div>

      <h2 className="text-xl font-semibold">{title}</h2>

      <p className="mt-2 text-sm text-muted-foreground">{description}</p>

      <Button className="mt-6 w-full" disabled={disabled} >
        {buttonText}
      </Button>
    </div>
  );
}
