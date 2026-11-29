"use client";

import Link from "next/link";
import { Menu } from "lucide-react";

import Logo from "@/components/brand/Logo";
import ThemeToggle from "@/components/ui/ThemeToggle";
import { useAuth } from "@/providers/AuthProvider";

type Props = {
  onMenuClick: () => void;
};

export default function Navbar({ onMenuClick }: Props) {
  const { user } = useAuth();
  const initial = user?.name?.trim().charAt(0).toUpperCase() || "?";

  return (
    <header className="sticky top-0 z-50 flex h-16 items-center justify-between border-b border-border bg-background/85 px-4 backdrop-blur-xl sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          aria-label="Toggle navigation"
          className="flex h-9 w-9 items-center justify-center rounded-xl border border-border hover:bg-secondary lg:hidden"
        >
          <Menu size={18} />
        </button>

        <Link href="/dashboard" aria-label="Klyro dashboard">
          <Logo showDescriptor />
        </Link>
      </div>

      <div className="flex shrink-0 items-center gap-3">
        <ThemeToggle />
        <Link
          href="/dashboard/profile"
          aria-label={user?.name ? `Profile: ${user.name}` : "Profile"}
          title={user?.name}
          className="flex h-9 w-9 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground"
        >
          {initial}
        </Link>
      </div>
    </header>
  );
}
