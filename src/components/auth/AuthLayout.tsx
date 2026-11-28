import Link from "next/link";
import { ReactNode } from "react";

import Logo from "@/components/brand/Logo";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-background px-4 py-10">
      <div className="k-grid-bg pointer-events-none absolute inset-0 -z-10" aria-hidden />
      <div
        className="pointer-events-none absolute left-1/2 top-0 -z-10 h-[28rem] w-[28rem] -translate-x-1/2 rounded-full blur-[140px]"
        style={{ background: "var(--glow)" }}
        aria-hidden
      />

      <div className="w-full max-w-md">
        <div className="mb-8 flex justify-center">
          <Link href="/" aria-label="Klyro home">
            <Logo size="lg" showDescriptor />
          </Link>
        </div>

        <div className="k-card p-6 sm:p-8">{children}</div>
      </div>
    </main>
  );
}
