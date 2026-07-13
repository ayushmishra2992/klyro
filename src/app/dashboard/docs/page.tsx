"use client";

import {
  Brain,
  FileText,
  Briefcase,
  Target,
  Mic,
  Trophy,
  ShieldCheck,

} from "lucide-react";
import {
  User,
  Mail,
  ExternalLink,
  GiftIcon,
  LinkIcon,
} from "lucide-react";

const sections = [
  {
    title: "Resume Analysis",
    icon: FileText,
    description:
      "Upload your resume and let AI analyze your technical skills, projects, strengths, and weaknesses.",
  },
  {
    title: "Job Analysis",
    icon: Briefcase,
    description:
      "Upload a Job Description to understand the required technologies, responsibilities, and expectations.",
  },
  {
    title: "Skill Gap Analysis",
    icon: Target,
    description:
      "Compare your resume against the job description to identify missing skills and improve interview readiness.",
  },
  {
    title: "AI Interview",
    icon: Mic,
    description:
      "Experience a realistic voice-based AI interview with automatic speech recognition, AI voice, and dynamic questions.",
  },
  {
    title: "Interview Report",
    icon: Trophy,
    description:
      "Receive an AI-generated report with overall score, strengths, improvements, skill breakdown, and feedback.",
  },
  {
    title: "Privacy",
    icon: ShieldCheck,
    description:
      "Your interview data, resume, and job descriptions are securely stored and only used to improve your interview experience.",
  },
];

export default function DocsPage() {
  return (
    <main className="mx-auto max-w-6xl space-y-8">
      <div>
        <div className="flex items-center gap-4">
          <Brain className="h-10 w-10 text-primary" />

          <div>
            <h1 className="text-4xl font-bold">NextRound AI Documentation</h1>

            <p className="text-muted-foreground">
              Learn how the platform works.
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        {sections.map((section) => {
          const Icon = section.icon;

          return (
            <div
              key={section.title}
              className="
group
rounded-3xl
border
border-border
bg-card

p-6

transition-all
duration-300

hover:-translate-y-1
hover:border-primary/30
hover:shadow-xl
"
            >
              <div
                className="
    mb-5
    flex
    h-12
    w-12
    items-center
    justify-center
    rounded-xl
    bg-primary/10
    transition-all
    duration-300
    group-hover:bg-primary
  "
              >
                <Icon className="h-6 w-6 text-primary group-hover:text-white" />
              </div>

              <h2 className="text-xl font-semibold">{section.title}</h2>

              <p className="mt-4 leading-6 text-sm text-muted-foreground">
                {section.description}
              </p>
            </div>
          );
        })}
      </div>

      <div className="rounded-3xl border border-border bg-card p-8">
        <h2 className="text-2xl font-semibold">Interview Workflow</h2>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-4 text-center">
          <div className="rounded-xl bg-primary/10 px-5 py-3">Resume</div>

          <span>→</span>

          <div className="rounded-xl bg-primary/10 px-5 py-3">
            Job Description
          </div>

          <span>→</span>

          <div className="rounded-xl bg-primary/10 px-5 py-3">Analysis</div>

          <span>→</span>

          <div className="rounded-xl bg-primary/10 px-5 py-3">Skill Gap</div>

          <span>→</span>

          <div className="rounded-xl bg-primary/10 px-5 py-3">AI Interview</div>

          <span>→</span>

          <div className="rounded-xl bg-primary/10 px-5 py-3">Report</div>
        </div>
      </div>

        <div className="rounded-3xl border border-border bg-card p-6">
  <div className="flex items-start gap-5">
    <div
      className="
        flex
        h-14
        w-14
        items-center
        justify-center
        rounded-full

        bg-linear-to-br
        from-[#0b5351]
        to-[#00a9a5]

        text-xl
        font-bold
        text-white
      "
    >
      S
    </div>

    <div className="flex-1">
      <h2 className="text-xl font-semibold">
        Built By
      </h2>

      <p className="mt-1 font-medium text-primary dark:text-white/80">
        Shivam Sharma
      </p>

      <p className="mt-3 text-sm leading-6 text-muted-foreground">
        Computer Science undergraduate passionate about AI Engineering,
        Generative AI, RAG Systems, AI Agents, and full-stack AI
        applications.
      </p>

      <div className="mt-5 flex flex-wrap gap-3">
        <a
          href="https://github.com/Shivamsharma9425?tab=repositories"
          target="_blank"
          className="flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm transition hover:bg-secondary/30"
        >
          <GiftIcon className="h-4 w-4" />
          GitHub
          <ExternalLink className="h-3 w-3" />
        </a>

        <a
          href="https://www.linkedin.com/in/shivam-sharma-b27b38246"
          target="_blank"
          className="flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm transition hover:bg-secondary/30"
        >
          <LinkIcon className="h-4 w-4" />
          LinkedIn
          <ExternalLink className="h-3 w-3" />
        </a>

        <a
          href="mailto:shivamblink2@gmail.com"
          className="flex items-center gap-2 rounded-xl border border-border px-4 py-2 text-sm transition hover:bg-secondary/30"
        >
          <Mail className="h-4 w-4" />
          Contact
        </a>
      </div>
    </div>
  </div>
</div>
        
      
      <div className="pb-2 text-center text-sm text-muted-foreground">
        NextRound AI • Version 1.0.0
      </div>
    </main>
  );
}
