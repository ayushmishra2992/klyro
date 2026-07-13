"use client";

import Link from "next/link";
import { Fragment } from "react";
import { Button } from "@/components/ui/button";
import {
  FileText,
  Briefcase,
  Target,
  Mic,
  Brain,
  BarChart3,
  ArrowRight,
  FileUp,
  BriefcaseBusiness,
  Sparkles,
  BrainCircuit,
  TrendingUp,
  ShieldCheck,
} from "lucide-react";

const whyUs = [
  {
    icon: Sparkles,
    title: "Tailored Interview Experience",
    description:
      "Every interview is generated using your resume and the target job description.",
  },
  {
    icon: BrainCircuit,
    title: "AI-Powered Feedback",
    description:
      "Receive detailed strengths, weaknesses, and actionable suggestions after every interview.",
  },
  {
    icon: TrendingUp,
    title: "Track Your Progress",
    description:
      "View interview history, compare scores, and monitor your improvement over time.",
  },
  {
    icon: ShieldCheck,
    title: "Hiring Readiness Score",
    description:
      "Measure how prepared you are for your target role before applying to companies.",
  },
];

const workflow = [
  {
    icon: FileUp,
    title: "Upload Resume",
  },
  {
    icon: BriefcaseBusiness,
    title: "Add Job",
  },
  {
    icon: Target,
    title: "Skill Gap",
  },
  {
    icon: Mic,
    title: "AI Interview",
  },
  {
    icon: BarChart3,
    title: "Hiring Report",
  },
];

const features = [
  {
    icon: FileText,
    title: "Resume Analysis",
    description: "Extract skills, education, projects and experience using AI.",
  },
  {
    icon: Briefcase,
    title: "Job Analysis",
    description:
      "Analyze job descriptions and identify required technical skills.",
  },
  {
    icon: Target,
    title: "Skill Gap",
    description: "Compare your resume with job requirements instantly.",
  },
  {
    icon: Mic,
    title: "AI Interview",
    description: "Practice personalized interviews based on your resume.",
  },
  {
    icon: Brain,
    title: "AI Evaluation",
    description: "Receive strengths, weaknesses and improvement suggestions.",
  },
  {
    icon: BarChart3,
    title: "Hiring Report",
    description: "Track interview scores and hiring readiness over time.",
  },
];

const techStack = [
  "Next.js",
  "TypeScript",
  "FastAPI",
  "MongoDB",
  "LangChain",
  "LangGraph",
  "Hugging Face",
  "React Query",
  "Tailwind CSS",
  "JWT",
  "Docker",
  "Vercel",
];

export default function Home() {
  return (
    <main className="relative min-h-screen  overflow-x-hidden bg-background text-foreground">
      {/* Background Effects */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        {/* Light */}
        {/* <div className="pointer-events-none absolute inset-0 overflow-hidden">
          <div className="absolute -top-44 left-1/2 h-[650px] w-[650px] -translate-x-1/2 rounded-full bg-[#bfdbf7]/60 blur-[180px]" />

          <div className="absolute bottom-0 -left-40 h-[450px] w-[450px] rounded-full bg-[#e1e5f2]/70 blur-[170px]" />

          <div className="absolute right-0 top-1/3 h-[350px] w-[350px] rounded-full bg-[#1f7a8c]/15 blur-[140px]" />
        </div> */}

        {/* Dark */}
        <div className="absolute inset-0 hidden dark:block">
          <div className="absolute -top-40 left-1/2 h-162.5 w-162.5 -translate-x-1/2 rounded-full bg-[#1f7a8c]/20 blur-[170px]" />

          <div className="absolute bottom-0 -left-32 h-112.5 w-112.5 rounded-full bg-[#0d3b4b]/60 blur-[160px]" />

          <div className="absolute right-0 top-1/3 h-87.5 w-87.5 rounded-full bg-[#bfdbf7]/10 blur-[130px]" />
        </div>
      </div>

      {/* hero section  */}
      <section className="relative overflow-hidden">
        {/* Background Glow */}

        <div className="absolute left-1/2 -top-30 -z-10 h-125 w-125 -translate-x-1/2 rounded-full bg-primary/20 blur-[140px]" />

        <div className="section flex flex-col items-center pt-20 pb-8 text-center">
          <div
            className="
    mb-6
    rounded-full
    border
    border-[#90c2e7]
    bg-[#00a9a5]/10
    px-5
    py-2
    text-sm
    font-semibold
    tracking-wide
    text-[#0b5351]
    shadow-sm

    dark:border-[#90c2e7]/50
    dark:bg-white/5
    dark:text-[#d9efff]
    dark:shadow-[0_0_20px_rgba(144,194,231,0.15)]
  "
          >
            AI Interview Preparation Platform
          </div>

          <h1
            className="
    bg-clip-text
    text-5xl
    font-black
    tracking-tight
    text-transparent
    md:text-7xl

    bg-linear-to-r
    from-[#092327]
    via-[#4e8098]
    to-[#00a9a5]

    dark:from-[#d9efff]
    dark:via-[#90c2e7]
    dark:to-[#00d4cf]
  "
          >
            NextRound AI
          </h1>

          <p className="mt-6 max-w-3xl text-base leading-8 text-muted-foreground md:text-lg">
            Prepare smarter for software engineering interviews with AI-powered
            resume analysis, personalized mock interviews, skill-gap detection,
            and detailed hiring reports.
          </p>

          <p className="mt-3 text-sm text-muted-foreground">
            Everything you need to become interview-ready.
          </p>

          <div className="mt-28 animate-bounce text-primary">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              className="h-7 w-7"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M19 9l-7 7-7-7"
              />
            </svg>
          </div>
        </div>
      </section>
      <div
        className="mx-auto h-px max-w-5xl bg-border bg-linear-to-r from-[#092327] via-[#4e8098] to-[#00a9a5] dark:from-[#d9efff]
    dark:via-[#90c2e7]
    dark:to-[#00d4cf]"
      />

      {/* feature section  */}
      <section className="section">
        <h2 className="section-title">Core Features</h2>

        <p className="section-description">
          Everything you need to prepare for software engineering interviews
          using AI.
        </p>

        <div className="mt-10 grid gap-8 md:grid-cols-2 lg:grid-cols-3">
          {features.map((feature) => {
            const Icon = feature.icon;

            return (
              <div
                key={feature.title}
                className="
  card-ai
  group
  p-8

  border-[#d7e8f2]
  bg-linear-to-br
  from-[#fbfdff]
  to-[#f2f8fc]

  flex
  flex-col
  items-center
  justify-center
  transition-all
  duration-300

  hover:-translate-y-1
  hover:border-[#90c2e7]
  hover:from-white
  hover:to-[#f8fcff]
  hover:shadow-xl

  dark:from-transparent
  dark:to-transparent
"
              >
                <div
                  className="
            mb-6
            flex
            h-14
            w-14
            items-center
            justify-center
            rounded-2xl

            bg-[#00a9a5]/10

            transition-all
            duration-300

            group-hover:bg-[#00a9a5]

            dark:bg-secondary
            dark:group-hover:bg-primary
          "
                >
                  <Icon
                    className="
              h-6
              w-6

              text-[#0b5351]

              transition-all
              duration-300

              group-hover:text-white

              dark:text-primary
              dark:group-hover:text-white
            "
                  />
                </div>

                <h3
                  className="
            mb-3
            text-xl
            font-bold
            tracking-tight

            text-[#092327]

            transition-colors
            duration-300

            group-hover:text-[#0b5351]

            dark:text-foreground
            dark:group-hover:text-foreground
          "
                >
                  {feature.title}
                </h3>

                <p
                  className="
            leading-7

            text-[#5b7284]

            dark:text-muted-foreground
          "
                >
                  {feature.description}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* how it works */}
      <section className="section">
        <h2 className="section-title">How It Works</h2>

        <p className="section-description">
          Five simple steps to become interview ready.
        </p>

        <div className="mt-12 flex flex-wrap items-center justify-center gap-4">
          {workflow.map((step, index) => {
            const Icon = step.icon;

            return (
              <Fragment key={step.title}>
                <div
                  className="
card-ai
group

h-52
w-40

border-[#d7e8f2]
bg-linear-to-br
from-[#fbfdff]
to-[#f2f8fc]

flex
flex-col
items-center
justify-center

p-8

text-center

transition-all
duration-300

hover:-translate-y-1
hover:border-[#90c2e7]
hover:from-white
hover:to-[#f8fcff]
hover:shadow-xl

dark:from-transparent
dark:to-transparent
"
                >
                  <div
                    className="
              mb-4
              flex
              h-12
              w-12
              items-center
              justify-center
              rounded-full
              bg-secondary
              transition-all
              duration-300
              group-hover:bg-primary
              "
                  >
                    <Icon
                      className="
                h-5
                w-5
                text-primary
                transition-all
                duration-300
                group-hover:text-white
                "
                    />
                  </div>

                  <p className="mb-1 text-xs font-medium text-primary">
                    Step {index + 1}
                  </p>

                  <h3 className="min-h-10 text-center text-sm font-semibold text-foreground">
  {step.title}
</h3>
                </div>

                {index !== workflow.length - 1 && (
                  <ArrowRight
                    className="
              hidden
              h-5
              w-5
              text-primary/70
              lg:block
              "
                  />
                )}
              </Fragment>
            );
          })}
        </div>
      </section>

      {/* why nextround section  */}
      <section className="section">
        <h2 className="section-title">Why Choose NextRound AI?</h2>

        <p className="section-description">
          Built for students and professionals preparing for technical
          interviews with personalized AI guidance.
        </p>

        <div className="mt-10 grid gap-5 md:grid-cols-2 ">
          {whyUs.map((item) => {
            const Icon = item.icon;

            return (
              <div
                key={item.title}
                className="card-ai group flex items-start gap-5 p-6
                card-ai
  

  border-[#d7e8f2]
  bg-linear-to-br
  from-[#fbfdff]
  to-[#f2f8fc]


  transition-all
  duration-300

  hover:-translate-y-1
  hover:border-[#90c2e7]
  hover:from-white
  hover:to-[#f8fcff]
  hover:shadow-xl

  dark:from-transparent
  dark:to-transparent"
              >
                <div
                  className="
  
    flex
    h-14
    w-14
    shrink-0
    items-center
    justify-center
    rounded-2xl

    bg-[#e8f7f7]

    transition-all
    duration-300

    group-hover:bg-[#00a9a5]
    group-hover:scale-105

    dark:bg-secondary
    dark:group-hover:bg-primary
  "
                >
                  <Icon
                    className="
      h-6
      w-6

      text-[#0b5351]

      transition-all
      duration-300

      group-hover:text-white

      dark:text-primary
      dark:group-hover:text-white
    "
                  />
                </div>

                <div>
                  <h3 className="mb-2 text-lg font-semibold text-foreground">
                    {item.title}
                  </h3>

                  <p className="text-sm leading-6 text-muted-foreground">
                    {item.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* CTA section  */}
      <section className="section">
        <div
          className="
  card-ai
  group
  p-8

  border-[#d7e8f2]
  bg-linear-to-br
  from-[#fbfdff]
  to-[#f2f8fc]

  flex
  flex-col
  items-center
  justify-center
  transition-all
  duration-300

  hover:-translate-y-1
  hover:border-[#90c2e7]
  hover:from-white
  hover:to-[#f8fcff]
  hover:shadow-xl

  dark:from-transparent
  dark:to-transparent
"
        >
          {/* Background Glow */}

          <div className="absolute inset-0 -z-10">
            {/* <div className="absolute left-1/2 top-0 h-60 w-60 -translate-x-1/2 rounded-full bg-primary/10 blur-[120px]" /> */}

            {/* <div className="absolute bottom-0 right-0 h-44 w-44 rounded-full bg-secondary/70 blur-[120px]" /> */}
          </div>

          <span
            className="
      inline-flex
      rounded-full
      bg-secondary
      px-4
      py-1
      text-xs
      font-semibold
      text-primary
      "
          >
            Start Your AI Interview Journey
          </span>

          <h2 className="mt-5 text-4xl font-bold tracking-tight text-foreground">
            Ready to Crack Your Next Interview?
          </h2>

          <p className="mx-auto mt-5 max-w-2xl text-base leading-7 text-muted-foreground">
            Upload your resume, analyze any job description, practice
            personalized AI interviews, and receive detailed hiring reports to
            improve every round.
          </p>

          <div className="mt-10 flex flex-wrap justify-center gap-4">
            <Link href="/signup">
              <Button
                size="lg"
                className="
          rounded-xl
          px-8
          py-6
          cursor-pointer
          text-white
          
          hover:bg-primary/90 
          "
              >
                Get Started Free
              </Button>
            </Link>

            <Link href="/login">
              <Button
                variant="outline"
                size="lg"
                className="
          rounded-xl
          px-8
          py-6
          cursor-pointer
          "
              >
                Login
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* build with section  */}
      <section className="section">
        <h2 className="section-title">Built With Modern Technologies</h2>

        <p className="section-description">
          Carefully selected tools powering every stage of the interview
          preparation pipeline.
        </p>

        <div className="mt-10 flex flex-wrap justify-center gap-3">
          {techStack.map((tech) => (
            <div
              key={tech}
              className="
        card-ai
        group
        border
        border-border
        bg-card
        px-5
        py-3
        text-sm
        font-medium
        text-foreground
        transition-all
        duration-300
        hover:-translate-y-1
        hover:border-primary
        hover:bg-primary
        hover:text-white
        hover:shadow-[0_10px_30px_rgba(31,122,140,.18)]
        "
            >
              {tech}
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-border bg-card/40 py-3">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-6 px-6 md:flex-row">
          <div>
            <h3 className="text-lg font-bold text-foreground">NextRound AI</h3>

            <p className="mt-1 text-sm text-muted-foreground">
              © {new Date().getFullYear()} NextRound AI • Built with Next.js,
              FastAPI, LangChain
            </p>
          </div>

          <div className="flex items-center gap-6 text-sm">
            <a
              href="https://github.com/Shivamsharma9425/NextRound-AI"
              target="_blank"
              rel="noopener noreferrer"
              className="cursor-pointer text-muted-foreground transition hover:text-primary text-md"
            >
              GitHub
            </a>
          </div>
        </div>
      </footer>
    </main>
  );
}
