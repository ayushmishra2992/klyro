import { ReactNode } from "react";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-background px-6">
      {/* Background Glow */}

      <div className="absolute left-1/2 top-0 -z-10 h-125 w-125 -translate-x-1/2 rounded-full bg-primary/15 blur-[150px]" />

      <div className="absolute -left-32 bottom-0 -z-10 h-87.5 w-87.5 rounded-full bg-secondary/10 blur-[120px]" />

      <div className="absolute -right-24 top-1/3 -z-10 h-75 w-75 rounded-full bg-primary/10 blur-[120px]" />

      <div
        className="
                w-full
                max-w-lg
                rounded-[32px]
                border
                border-border
                bg-card/90
                p-10
                shadow-2xl
                backdrop-blur-xl
                "
      >
        <div className="mb-10 text-center">
  <h1
    className="
      bg-linear-to-r
      from-[#092327]
      via-[#4e8098]
      to-[#00a9a5]

      bg-clip-text
      text-5xl
      font-black
      tracking-tight
      text-transparent

      dark:from-[#d9efff]
      dark:via-[#90c2e7]
      dark:to-[#00d4cf]
    "
  >
    NextRound AI
  </h1>
</div>

        {children}
      </div>
    </main>
  );
}
