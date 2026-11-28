import { cn } from "@/lib/utils";

/**
 * Klyro mark: a rounded square holding a stylised "K" whose upper stroke
 * resolves into a signal arc — "decoding" an interview.
 */
export function LogoMark({ className, title }: { className?: string; title?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      className={cn("h-8 w-8 shrink-0", className)}
      role={title ? "img" : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
    >
      <defs>
        <linearGradient id="klyro-mark" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#4F8CFF" />
          <stop offset="1" stopColor="#1D4ED8" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="8" fill="url(#klyro-mark)" />
      <path d="M11 8.5v15" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
      <path d="M11.5 16.2 20.5 23.5" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
      <path
        d="M11.5 15.8c3.4-.4 6.6-2.6 8.4-6.3"
        stroke="#fff"
        strokeWidth="2.6"
        strokeLinecap="round"
        fill="none"
      />
      <circle cx="22.6" cy="8.6" r="1.7" fill="#BFD7FF" />
    </svg>
  );
}

interface LogoProps {
  className?: string;
  showDescriptor?: boolean;
  size?: "sm" | "md" | "lg";
}

export default function Logo({ className, showDescriptor = false, size = "md" }: LogoProps) {
  const text = { sm: "text-lg", md: "text-xl", lg: "text-3xl" }[size];
  const mark = { sm: "h-7 w-7", md: "h-8 w-8", lg: "h-11 w-11" }[size];

  return (
    <span className={cn("inline-flex items-center gap-2.5", className)}>
      <LogoMark className={mark} />
      <span className="flex flex-col leading-none">
        <span className={cn("font-semibold tracking-tight text-foreground", text)}>Klyro</span>
        {showDescriptor && (
          <span className="mt-1 text-[10px] font-medium uppercase tracking-[0.2em] text-muted-foreground">
            AI Interview Intelligence
          </span>
        )}
      </span>
    </span>
  );
}
