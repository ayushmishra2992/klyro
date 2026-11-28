"use client";

import SpeechRecognition, {
  useSpeechRecognition,
} from "react-speech-recognition";
import { Button } from "@/components/ui/button";
import { useEffect, useRef } from "react";

import { buildVoiceMeta, type AnswerMeta, type TranscriptEvent } from "@/lib/answerTiming";

type Props = {
  onFinish: (answer: string, meta: AnswerMeta) => void;
  disabled?: boolean;
  autoSubmit: boolean;
  silenceDuration: number;
};

/**
 * Captures one spoken answer.
 *
 * A single silence timer controls submission and only runs when auto-submit
 * is enabled. Each mounted box submits at most once, which prevents the
 * duplicate submissions the original two-timer version produced.
 */
export default function SpeechRecognitionBox({
  onFinish,
  disabled,
  autoSubmit,
  silenceDuration,
}: Props) {
  const { transcript, resetTranscript } = useSpeechRecognition();

  const timer = useRef<NodeJS.Timeout | null>(null);
  const submitted = useRef(false);
  // Approximate timing (M6): when listening started and when the transcript changed.
  const startAt = useRef<number | null>(null);
  const events = useRef<TranscriptEvent[]>([]);

  // Start each answer with an empty transcript (the hook's transcript is
  // shared across mounts and would otherwise carry over the last answer).
  useEffect(() => {
    resetTranscript();
    submitted.current = false;
    events.current = [];
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [resetTranscript]);

  // Record a timestamp each time the recognised text changes.
  useEffect(() => {
    if (disabled || startAt.current === null || !transcript.trim()) return;
    events.current.push({ at: Date.now(), text: transcript });
  }, [transcript, disabled]);

  /** `endAt` lets auto-submit exclude the silence wait from the duration. */
  const submit = (text: string, endAt?: number) => {
    if (submitted.current || !text.trim()) return;
    submitted.current = true;
    if (timer.current) clearTimeout(timer.current);
    SpeechRecognition.stopListening();
    const now = Date.now();
    const meta = buildVoiceMeta(startAt.current ?? now, events.current, endAt ?? now, text.trim());
    onFinish(text.trim(), meta);
    resetTranscript();
  };

  // Auto-submit after `silenceDuration` seconds without new speech.
  useEffect(() => {
    if (!autoSubmit || disabled || !transcript.trim()) return;

    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      const last = events.current[events.current.length - 1];
      submit(transcript, last?.at);
    }, silenceDuration * 1000);
    // `submit` is intentionally excluded: it only reads refs and props.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [transcript, autoSubmit, disabled, silenceDuration]);

  useEffect(() => {
    if (disabled) {
      SpeechRecognition.stopListening();
      return;
    }

    // The interviewer finished speaking: the answer clock starts now.
    if (startAt.current === null) startAt.current = Date.now();
    SpeechRecognition.startListening({ continuous: true, language: "en-US" });

    return () => {
      SpeechRecognition.stopListening();
    };
  }, [disabled]);

  return (
    <div className="flex flex-1 flex-col border border-border bg-card/60 px-6 py-6 backdrop-blur-md">
      <div className="mb-2 flex items-center gap-3">
        <span className="h-3 w-3 animate-pulse rounded-full bg-red-500" />
        <p className="font-medium">Listening...</p>
      </div>

      <div className="mb-2 flex items-center justify-between">
        <p className="text-sm text-muted-foreground">Voice Input</p>
        <span
          className={`rounded-full px-3 py-1 text-xs font-medium ${
            disabled
              ? "bg-secondary text-muted-foreground"
              : "bg-green-500/20 text-green-600"
          }`}
        >
          {disabled ? "Muted" : "Active"}
        </span>
      </div>

      <div className="hidden h-full min-h-20 bg-secondary/50 p-3 sm:block">
        {transcript ? (
          <p className="text-md leading-8">{transcript}</p>
        ) : (
          <p className="text-sm italic text-muted-foreground">Start speaking...</p>
        )}
      </div>

      {!autoSubmit && (
        <div className="mt-3 flex justify-start">
          <Button
            onClick={() => submit(transcript)}
            disabled={!transcript.trim() || disabled}
            className="cursor-pointer bg-primary text-white hover:bg-primary/90"
          >
            Submit Answer
          </Button>
        </div>
      )}
    </div>
  );
}
