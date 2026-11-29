"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Camera, CheckCircle2, Mic, Volume2, Wifi, XCircle } from "lucide-react";
import { toast } from "sonner";

import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { startInterview } from "@/services/interview";
import { getErrorMessage, getErrorStatus } from "@/lib/errors";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  interviewId: string;
  status: string;
}

type Check = boolean | null; // null = not checked yet

async function checkDevice(constraints: MediaStreamConstraints): Promise<boolean> {
  try {
    const stream = await navigator.mediaDevices.getUserMedia(constraints);
    // Release the device immediately; this is only a permission check.
    stream.getTracks().forEach((t) => t.stop());
    return true;
  } catch {
    return false;
  }
}

function networkQuality(): string {
  const connection = (navigator as Navigator & { connection?: { downlink?: number } }).connection;
  if (!connection?.downlink) return "Good";
  if (connection.downlink >= 10) return "Excellent";
  if (connection.downlink >= 3) return "Good";
  return "Poor";
}

function StatusIcon({ ok }: { ok: Check }) {
  if (ok === null) return <span className="text-sm text-muted-foreground">Checking…</span>;
  return ok ? (
    <span className="flex items-center gap-1 text-sm text-success">
      <CheckCircle2 className="h-4 w-4" /> Ready
    </span>
  ) : (
    <span className="flex items-center gap-1 text-sm text-destructive">
      <XCircle className="h-4 w-4" /> Blocked
    </span>
  );
}

export default function InterviewReadinessModal({ open, onOpenChange, interviewId, status }: Props) {
  const router = useRouter();

  const [micReady, setMicReady] = useState<Check>(null);
  const [cameraReady, setCameraReady] = useState<Check>(null);
  const [speakerReady, setSpeakerReady] = useState(false);
  const [network, setNetwork] = useState("Checking…");
  const [joining, setJoining] = useState(false);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    const run = async () => {
      const [mic, cam] = await Promise.all([checkDevice({ audio: true }), checkDevice({ video: true })]);
      if (cancelled) return;
      setMicReady(mic);
      setCameraReady(cam);
      setNetwork(networkQuality());
    };
    void run();
    return () => {
      cancelled = true;
    };
  }, [open]);

  const playSpeaker = () => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance("This is a Klyro audio check."));
  };

  const joinInterview = async () => {
    setJoining(true);
    try {
      if (status === "created") {
        await startInterview(interviewId);
      }
      router.push(`/dashboard/interview/${interviewId}`);
    } catch (error: unknown) {
      // 409 = already started elsewhere; joining is still fine.
      if (getErrorStatus(error) === 409) {
        router.push(`/dashboard/interview/${interviewId}`);
        return;
      }
      toast.error(getErrorMessage(error, "Could not start the interview."));
      setJoining(false);
    }
  };

  const rows = [
    { icon: Mic, label: "Microphone", value: <StatusIcon ok={micReady} /> },
    {
      icon: Camera,
      label: "Camera (optional self-view)",
      value: <StatusIcon ok={cameraReady} />,
    },
    { icon: Wifi, label: "Network", value: <span className="text-sm">{network}</span> },
  ];

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="text-xl">Interview readiness</DialogTitle>
        </DialogHeader>

        <p className="text-sm text-muted-foreground">Let&apos;s check your setup before you join.</p>

        <div className="mt-2 space-y-4">
          {rows.map(({ icon: Icon, label, value }) => (
            <div key={label} className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Icon className="h-4 w-4 text-brand" />
                <span className="text-sm">{label}</span>
              </div>
              {value}
            </div>
          ))}

          <div className="rounded-xl bg-secondary p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Volume2 className="h-4 w-4 text-brand" />
                <span className="text-sm">Speaker</span>
              </div>
              <Button size="sm" variant="outline" onClick={playSpeaker}>
                Play test
              </Button>
            </div>
            <div className="mt-3 flex items-center justify-between">
              <span className="text-sm text-muted-foreground">Can you hear the audio?</span>
              <Button size="sm" variant={speakerReady ? "default" : "outline"} onClick={() => setSpeakerReady(true)}>
                {speakerReady ? "Confirmed" : "Yes"}
              </Button>
            </div>
          </div>
        </div>

        {micReady === false && (
          <p className="text-sm text-destructive">
            Microphone access is blocked. You can still join and type your answers.
          </p>
        )}

        <Button className="mt-2 h-10 w-full" disabled={!speakerReady || joining} onClick={joinInterview}>
          {joining ? "Joining…" : "Join interview"}
        </Button>
      </DialogContent>
    </Dialog>
  );
}
