"use client";

import { useRouter } from "next/navigation";
import { Download, LayoutDashboard, LineChart } from "lucide-react";

import { Button } from "@/components/ui/button";

export default function ReportActions({ onDownload }: { onDownload: () => void }) {
  const router = useRouter();
  return (
    <div className="flex flex-wrap gap-3">
      <Button className="h-10 px-5" onClick={onDownload}>
        <Download className="mr-1.5 h-4 w-4" /> Download PDF
      </Button>
      <Button variant="outline" className="h-10 px-5" onClick={() => router.push("/dashboard/skills")}>
        <LineChart className="mr-1.5 h-4 w-4" /> View skill progress
      </Button>
      <Button variant="outline" className="h-10 px-5" onClick={() => router.push("/dashboard")}>
        <LayoutDashboard className="mr-1.5 h-4 w-4" /> Back to dashboard
      </Button>
    </div>
  );
}
