"use client";

import SpeechRecognition, {
  useSpeechRecognition,
} from "react-speech-recognition";
import { Button } from "@/components/ui/button";
import { useEffect, useRef } from "react";

type Props = {
  onFinish: (answer: string) => void;

  disabled?: boolean;

  autoSubmit: boolean;

  silenceDuration: number;
};

export default function SpeechRecognitionBox({
  onFinish,

  disabled,

  autoSubmit,

  silenceDuration,
}: Props) {
  const { transcript, resetTranscript } = useSpeechRecognition();

  const lastTranscript = useRef("");

  const silenceTimer = useRef<NodeJS.Timeout | null>(null);
  const timer = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {

  if (!autoSubmit) return;

  if (!transcript.trim()) return;

  if (timer.current) {

    clearTimeout(timer.current);

  }

  timer.current = setTimeout(() => {

    onFinish(transcript);

  }, silenceDuration * 1000);

}, [transcript]);

  useEffect(() => {
    if (disabled) {
      SpeechRecognition.stopListening();

      return;
    }

    SpeechRecognition.startListening({
      continuous: true,

      language: "en-US",
    });

    return () => {
      SpeechRecognition.stopListening();
    };
  }, [disabled]);

  useEffect(() => {
    if (!transcript) return;

    if (transcript === lastTranscript.current) return;

    lastTranscript.current = transcript;

    if (silenceTimer.current) clearTimeout(silenceTimer.current);

    silenceTimer.current = setTimeout(() => {
      if (transcript.length > 40) {
        onFinish(transcript);

        resetTranscript();
      }
    }, 4000);
  }, [transcript]);

  useEffect(() => {
  return () => {
    if (timer.current) {
      clearTimeout(timer.current);
    }
  };
}, []);

  return (
    <div className="flex
    flex-1
    flex-col
    py-6 border border-border bg-card/60 backdrop-blur-md  px-6">
      <div className="mb-2 flex items-center gap-3 ">
        <span className="h-3 w-3 animate-pulse rounded-full bg-red-500" />

        <p className="font-medium">Listening...</p>
      </div>

      <div className="mb-2 flex items-center justify-between">
        <p className="text-sm text-muted-foreground">Voice Input</p>

        <span
          className={`rounded-full px-3 py-1 text-xs font-medium ${
            disabled ? "bg-secondary text-black/70" : "bg-green-500/20 text-green-600"
          }`}
        >
          {disabled ? "Muted" : "Active"}
        </span>
      </div>

      <div className="min-h-20 h-full hidden sm:block bg-secondary/50 p-3">
        {transcript ? (
          <p className="text-md leading-8">{transcript}</p>
        ) : (
          <p className="text-muted-foreground italic text-sm ">Start speaking...</p>
        )}
      </div>
      {!autoSubmit && (
  <div className="mt-3 flex justify-start">
    <Button
      onClick={() => onFinish(transcript)}
      disabled={!transcript.trim()}
      className="bg-primary text-white hover:bg-primary/90 cursor-pointer" 
    >
      Submit Answer
    </Button>
  </div>
)}
    </div>
  );
  
}
