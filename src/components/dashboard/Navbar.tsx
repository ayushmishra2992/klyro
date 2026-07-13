"use client";

import { Menu } from "lucide-react";
import ThemeToggle from "@/components/ui/ThemeToggle";

type Props = {
  onMenuClick: () => void;
};

export default function Navbar({ onMenuClick }: Props) {
  return (
    <header
      className="
    sticky
    top-0
    z-50
    h-19
    flex
    items-center
    justify-between

    border-b
    border-border

    bg-background/90
    backdrop-blur-xl

    shadow-sm

    px-4
    

    sm:px-6
    lg:px-8
  "
    >
      <div className="flex items-center gap-4">
        <button
          onClick={onMenuClick}
          className="
      flex
      h-10
      w-10
      items-center
      justify-center
      rounded-xl
      border
      border-border
      lg:hidden
    "
        >
          <Menu size={20} />
        </button>

        
      
      {/* Logo */}

      <div className="min-w-0">
        <h1
          className="
        truncate

        bg-linear-to-r
        from-[#092327]
        via-[#4e8098]
        to-[#00a9a5]

        bg-clip-text
        text-2xl
        font-black
        tracking-tight
        text-transparent

        sm:text-3xl

        dark:from-[#d9efff]
        dark:via-[#90c2e7]
        dark:to-[#00d4cf]
      "
        >
          NextRound AI
        </h1>

        <p
          className="
        hidden
        sm:block

        text-[11px]
        font-semibold
        tracking-[0.18em]
        text-muted-foreground
      "
        >
          AI Interview Platform
        </p>
      </div>
      </div>

      {/* Right */}

      <div className="flex shrink-0 items-center gap-2 sm:gap-4">
        <ThemeToggle />

        <button
          className="
        flex
        h-9
        w-9
        items-center
        justify-center

        rounded-full

        bg-linear-to-br
        from-[#0b5351]
        to-[#00a9a5]

        text-sm
        font-bold
        text-white

        shadow-md
        transition-all
        duration-300

        hover:scale-105
        hover:shadow-lg

        sm:h-10
        sm:w-10

        dark:shadow-primary/20
      "
        >
          S
        </button>
      </div>
    </header>
  );
}
