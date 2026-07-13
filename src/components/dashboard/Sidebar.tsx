"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

import {
  LayoutDashboard,
  History,
  User,
  Settings,
  BookOpen,
  LogOut,
} from "lucide-react";

import { Button } from "@/components/ui/button";

const items = [
  {
    label: "Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
  },
  {
    label: "Interview History",
    href: "/dashboard/history",
    icon: History,
  },
  {
    label: "Profile",
    href: "/dashboard/profile",
    icon: User,
  },
  {
    label: "Settings",
    href: "/dashboard/settings",
    icon: Settings,
  },
  {
    label: "Documentation",
    href: "/dashboard/docs",
    icon: BookOpen,
  },
];

type Props = {
  open: boolean;
  onClose: () => void;
};

export default function Sidebar({ open, onClose }: Props) {
  const pathname = usePathname();

  const router = useRouter();

  const logout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("resume-analysis");
    localStorage.removeItem("job-analysis");
    localStorage.removeItem("skill-gap");
    localStorage.removeItem("interview-preview");
    router.push("/login");
  };

  return (
    <>
      {open && (
        <div
          className="
        fixed
        inset-0
        z-40
        bg-black/40
        backdrop-blur-sm
        lg:hidden
      "
          onClick={onClose}
        />
      )}

      <aside
        className={`
fixed
left-0
top-19

z-50

h-[calc(100vh-76px)]
w-72

border-r
border-border
bg-card

flex
flex-col

transition-transform
duration-300

${open ? "translate-x-0" : "-translate-x-full"}

lg:sticky
lg:translate-x-0
lg:flex
`}
      >
        {/* Navigation */}

        <nav className="flex-1 space-y-3 overflow-y-auto px-4 py-6">
          {items.map((item) => {
            const Icon = item.icon;

            const active = pathname === item.href;

            return (
              <Link
                key={item.label}
                href={item.href}
                onClick={onClose}
                className={`
              group
              flex
              items-center
              gap-3
              rounded-2xl
              px-4
              py-3
              font-medium
              transition-all
              duration-300

              ${
                active
                  ? `
      bg-primary
      text-white
      shadow-lg
      shadow-primary/20
    `
                  : `
      text-muted-foreground

      hover:bg-secondary
      hover:text-foreground
      hover:translate-x-1

      dark:hover:bg-primary/10
      dark:hover:text-white
    `
              }
            `}
              >
                <Icon
                  size={20}
                  className={`
    transition-all
    duration-300

    ${active ? "text-white" : "text-primary group-hover:scale-110"}
  `}
                />

                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Bottom */}

        <div className="border-t border-border p-5">
          <Button
            variant="ghost"
            onClick={logout}
            className="
    group
    flex
    w-full
    items-center
    justify-center
    gap-2
    rounded-2xl
    
    

    transition-all
    duration-300
        cursor-pointer
    hover:bg-red-50
    hover:text-red-600
    hover:translate-x-1

    dark:hover:bg-red-500/10
    dark:hover:text-red-400
  "
          >
            <LogOut
              className="
      mr-3
      h-5
      w-5
        
      transition-transform
      duration-300

      group-hover:-translate-x-1
    "
            />
            Logout
          </Button>
        </div>
      </aside>
    </>
  );
}
