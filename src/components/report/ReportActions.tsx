"use client";

import { Button } from "@/components/ui/button";
import { Download, RotateCcw, Home } from "lucide-react";
import { useRouter } from "next/navigation";

interface Props {
  onDownload: () => void;
}
export default function ReportActions({ onDownload }: Props) {
  const router = useRouter();

  return (
    <div className="flex flex-wrap justify-center gap-4">
      <Button size="lg" className="px-8 text-white" onClick={onDownload}>
        <Download className="mr-2 h-5 w-5 " />
        Download Report
      </Button>

      <Button
        size="lg"
        variant="secondary"
        className="px-8"
        onClick={() => router.push("/dashboard")}
      >
        <RotateCcw className="mr-2 h-5 w-5" />
        Retake Interview
      </Button>

      <Button
        size="lg"
        variant="outline"
        className="px-8 border border-primary/50 dark:border-primary"
        onClick={() => router.push("/dashboard")}
      >
        <Home className="mr-2 h-5 w-5" />
        Dashboard
      </Button>
    </div>
  );
}
