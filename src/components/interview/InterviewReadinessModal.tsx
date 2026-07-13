"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import { Button } from "@/components/ui/button";

import { Camera, Mic, Volume2, Wifi } from "lucide-react";

import { startInterview } from "@/services/interview";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  interviewId: string;
  status: string;
}

export default function InterviewReadinessModal({
  open,
  onOpenChange,
  interviewId,
  status,
}: Props) {
  const router = useRouter();

  const [micReady, setMicReady] = useState(false);

  const [cameraReady, setCameraReady] = useState(false);

  const [speakerReady, setSpeakerReady] = useState(false);

  const [network, setNetwork] = useState("Checking...");

  useEffect(() => {
    if (open) {
      checkMic();

      checkCamera();

      checkNetwork();
    }
  }, [open]);

  const checkMic = async () => {
    try {
      await navigator.mediaDevices.getUserMedia({
        audio: true,
      });

      setMicReady(true);
    } catch {
      setMicReady(false);
    }
  };

  const checkCamera = async () => {
    try {
      await navigator.mediaDevices.getUserMedia({
        video: true,
      });

      setCameraReady(true);
    } catch {
      setCameraReady(false);
    }
  };

  const checkNetwork = () => {
    const connection = (navigator as any).connection;

    if (!connection) {
      setNetwork("Good");

      return;
    }

    if (connection.downlink >= 10) setNetwork("Excellent");
    else if (connection.downlink >= 3) setNetwork("Good");
    else setNetwork("Poor");
  };

  const playSpeaker = () => {
    const audio = new Audio("/welcome.mp3");

    audio.play();
  };

  const joinInterview = async () => {
    if (status === "created") {
      await startInterview(interviewId);
    }

    router.push(`/dashboard/interview/${interviewId}`);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg bg-[#1B6D7E]">
        <DialogHeader>
          <DialogTitle className="text-center text-2xl">
            Interview Readiness
          </DialogTitle>
        </DialogHeader>

        <p className="text-center text-sm text-muted-foreground">
          Before joining, let's verify your setup.
        </p>

        <div className="mt-6 space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Mic className="h-5 w-5 text-white" />

              <span>Microphone</span>
            </div>

            <span>{micReady ? "✅ Ready" : "❌"}</span>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Camera className="h-5 w-5 text-white" />

              <span>Camera</span>
            </div>

            <span>{cameraReady ? "✅ Ready" : "❌"}</span>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Volume2 className="h-5 w-5 text-white" />

              <span>Speaker</span>
            </div>

            <Button size="sm" variant="outline" onClick={playSpeaker}>
              Play
            </Button>
          </div>

          <p className="text-sm text-muted-foreground">
            Can you hear the audio?
          </p>

          <div className="flex gap-3">
            <Button size="sm" onClick={() => setSpeakerReady(true)}>
              Yes
            </Button>

            <Button size="sm" variant="outline" onClick={playSpeaker}>
              Replay
            </Button>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Wifi className="h-5 w-5 text-white" />

              <span>Network</span>
            </div>

            <span>{network}</span>
          </div>
        </div>

        <Button
          className="mt-6 w-full bg-card hover:bg-card/80 cursor-pointer"
          disabled={!(micReady && cameraReady && speakerReady)}
          onClick={joinInterview}
        >
          Join Interview
        </Button>
      </DialogContent>
    </Dialog>
  );
}
