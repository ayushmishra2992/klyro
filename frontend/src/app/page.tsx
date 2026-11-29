import Link from "next/link";
import {
  ArrowRight,
  BrainCircuit,
  FileSearch,
  LineChart,
  MessagesSquare,
  Mic,
  ShieldCheck,
  Sparkles,
  Target,
} from "lucide-react";

import Logo from "@/components/brand/Logo";
import ThemeToggle from "@/components/ui/ThemeToggle";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const features = [
  {
    icon: BrainCircuit,
    title: "Adaptive AI interviewer",
    description:
      "Questions get harder when you're strong and dig deeper when you're unsure. Choose a friendly, technical, senior-engineer or pressure interviewer.",
  },
  {
    icon: FileSearch,
    title: "Project defense",
    description:
      "Klyro reads the projects on your resume and asks about architecture, trade-offs and your personal contribution — the questions real interviewers ask.",
  },
  {
    icon: Sparkles,
    title: "Answer improvement",
    description:
      "Every answer gets a score with a reason, a rubric breakdown (or STAR for behavioral questions), and an improved version built only from what you said.",
  },
  {
    icon: LineChart,
    title: "Skill tracking",
    description:
      "A skill profile that updates after every interview, showing what's strong, what's slipping, and what you haven't practiced in a while.",
  },
  {
    icon: Target,
    title: "Resume and role match",
    description:
      "Compare your resume with a target job description to see matched and missing skills before you apply.",
  },
  {
    icon: Mic,
    title: "Voice practice",
    description:
      "Answer out loud, in your browser, the way you will in the real interview. Download a report when you're done.",
  },
];

const steps = [
  { title: "Add your resume", description: "Upload a PDF. Klyro extracts your skills and projects." },
  { title: "Pick a target role", description: "Paste the job description you're preparing for." },
  { title: "Practice live", description: "A voice interview that adapts to how you answer." },
  { title: "Review and improve", description: "See what was missing, how to say it better, and what to study next." },
];

const principles = [
  {
    icon: ShieldCheck,
    title: "Grounded, not invented",
    description:
      "Improved answers only use what you actually said. New material is listed separately as concepts to learn — Klyro never claims experience you don't have.",
  },
  {
    icon: MessagesSquare,
    title: "Clear about what's inferred",
    description:
      "Resume claims, things you confirmed in the interview, and AI inferences are labelled separately. Unverified isn't the same as untrue.",
  },
];

function PreviewCard() {
  return (
    <div className="k-card relative w-full max-w-md p-5 text-left" aria-label="Illustrative example of Klyro feedback">
      <div className="mb-4 flex items-center justify-between">
        <span className="k-chip">Illustrative example</span>
        <span className="text-xs text-muted-foreground">Question 3 · Follow-up</span>
      </div>

      <p className="text-sm font-medium leading-6">
        You said the fleet dashboard handled real-time updates. How did you keep vehicle positions consistent when the
        database was under load?
      </p>

      <div className="mt-5 grid grid-cols-3 gap-2 text-center">
        {[
          ["Correctness", "7"],
          ["Reasoning", "5"],
          ["Trade-offs", "4"],
        ].map(([label, value]) => (
          <div key={label} className="rounded-xl bg-secondary px-2 py-3">
            <p className="text-lg font-semibold">{value}</p>
            <p className="text-[11px] text-muted-foreground">{label}</p>
          </div>
        ))}
      </div>

      <div className="mt-5 space-y-3 text-sm">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand">Improved answer</p>
          <p className="mt-1 leading-6 text-muted-foreground">
            &ldquo;We pushed position updates over WebSockets and batched writes to PostgreSQL every few seconds, so a
            slow write never blocked the live view…&rdquo;
          </p>
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-brand">Concept to learn</p>
          <p className="mt-1 text-muted-foreground">Write-behind caching and its consistency trade-offs</p>
        </div>
      </div>
    </div>
  );
}

export default function HomePage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Navigation */}
      <header className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link href="/" aria-label="Klyro home">
            <Logo />
          </Link>

          <nav className="hidden items-center gap-8 text-sm text-muted-foreground md:flex" aria-label="Primary">
            <a href="#features" className="hover:text-foreground">Features</a>
            <a href="#how-it-works" className="hover:text-foreground">How it works</a>
            <a href="#principles" className="hover:text-foreground">Principles</a>
          </nav>

          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Link href="/login" className={cn(buttonVariants({ variant: "ghost" }), "hidden h-9 px-3 sm:inline-flex")}>
              Log in
            </Link>
            <Link href="/signup" className={cn(buttonVariants(), "h-9 px-4")}>
              Start Practicing
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero */}
        <section className="relative overflow-hidden">
          <div className="k-grid-bg pointer-events-none absolute inset-0 -z-10" aria-hidden />
          <div
            className="pointer-events-none absolute left-1/2 top-0 -z-10 h-[32rem] w-[40rem] -translate-x-1/2 rounded-full blur-[160px]"
            style={{ background: "var(--glow)" }}
            aria-hidden
          />

          <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 pb-20 pt-16 sm:px-6 lg:grid-cols-[1.1fr_1fr] lg:pt-24">
            <div>
              <p className="eyebrow">Klyro · AI Interview Intelligence</p>
              <h1 className="mt-5 text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl lg:text-6xl">
                Your Next Interview, <span className="text-brand">Decoded.</span>
              </h1>
              <p className="mt-6 max-w-xl text-lg leading-8 text-muted-foreground">
                Practice smarter. Understand your weaknesses. Build the skills to get hired.
              </p>

              <div className="mt-9 flex flex-col gap-3 sm:flex-row">
                <Link href="/signup" className={cn(buttonVariants(), "h-11 px-6 text-base")}>
                  Start Practicing
                  <ArrowRight className="ml-1 h-4 w-4" />
                </Link>
                <a href="#features" className={cn(buttonVariants({ variant: "outline" }), "h-11 px-6 text-base")}>
                  Explore Features
                </a>
              </div>

              <p className="mt-6 text-sm text-muted-foreground">
                Works in Chrome and Edge, which support in-browser speech recognition.
              </p>
            </div>

            <div className="flex justify-center lg:justify-end">
              <PreviewCard />
            </div>
          </div>
        </section>

        {/* Features */}
        <section id="features" className="section scroll-mt-16">
          <p className="eyebrow">Features</p>
          <h2 className="section-title mt-3">Built around how interviews actually go</h2>
          <p className="section-description">
            Not a question bank. Klyro listens to your answers, follows up where it matters, and remembers what you need to
            work on.
          </p>

          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {features.map(({ icon: Icon, title, description }) => (
              <article key={title} className="k-card p-6">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
                  <Icon className="h-5 w-5 text-brand" aria-hidden />
                </div>
                <h3 className="mt-5 text-base font-semibold">{title}</h3>
                <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p>
              </article>
            ))}
          </div>
        </section>

        {/* How it works */}
        <section id="how-it-works" className="scroll-mt-16 border-y border-border bg-surface">
          <div className="section">
            <p className="eyebrow">How it works</p>
            <h2 className="section-title mt-3">From resume to ready in four steps</h2>

            <ol className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map((step, index) => (
                <li key={step.title} className="k-card p-6">
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                    {index + 1}
                  </span>
                  <h3 className="mt-5 font-semibold">{step.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-muted-foreground">{step.description}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Principles */}
        <section id="principles" className="section scroll-mt-16">
          <p className="eyebrow">Principles</p>
          <h2 className="section-title mt-3">Feedback you can trust</h2>

          <div className="mt-12 grid gap-4 md:grid-cols-2">
            {principles.map(({ icon: Icon, title, description }) => (
              <article key={title} className="k-card flex gap-4 p-6">
                <Icon className="mt-0.5 h-5 w-5 shrink-0 text-brand" aria-hidden />
                <div>
                  <h3 className="font-semibold">{title}</h3>
                  <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p>
                </div>
              </article>
            ))}
          </div>
        </section>

        {/* CTA */}
        <section className="mx-auto max-w-6xl px-4 pb-24 sm:px-6">
          <div className="k-card flex flex-col items-start justify-between gap-6 p-8 sm:flex-row sm:items-center sm:p-10">
            <div>
              <h2 className="text-2xl font-semibold tracking-tight">Ready for your next round?</h2>
              <p className="mt-2 text-muted-foreground">Create an account and run your first interview in minutes.</p>
            </div>
            <Link href="/signup" className={cn(buttonVariants(), "h-11 px-6 text-base")}>
              Start Practicing
              <ArrowRight className="ml-1 h-4 w-4" />
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 text-sm text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex items-center gap-3">
            <Logo size="sm" />
            <span>© {new Date().getFullYear()} Klyro</span>
          </div>
          <p>
            Built on{" "}
            <a
              href="https://github.com/Shivamsharma9425/NextRoundAI-frontend"
              className="underline underline-offset-4 hover:text-foreground"
              target="_blank"
              rel="noopener noreferrer"
            >
              NextRoundAI
            </a>{" "}
            by Shivam Sharma.
          </p>
        </div>
      </footer>
    </div>
  );
}
