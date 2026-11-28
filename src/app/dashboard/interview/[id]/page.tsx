"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useSpeechRecognition } from "react-speech-recognition";
import ReactSpeechRecognition from "react-speech-recognition";
import { Keyboard, Mic } from "lucide-react";
import { toast } from "sonner";

import { getFirstQuestion, submitResponse } from "@/services/question";
import Waveform from "@/components/interview/Waveform";
import SpeechRecognitionBox from "@/components/interview/SpeechRecognition";
import CameraPreview from "@/components/interview/CameraPreview";
import Avatar from "@/components/interview/Avatar";
import InterviewTimer from "@/components/interview/InterviewTimer";
import QuestionText from "@/components/interview/QuestionText";
import { Button } from "@/components/ui/button";
import { getErrorMessage } from "@/lib/errors";
import { DEFAULT_SETTINGS, loadSettings, type InterviewSettings } from "@/lib/settings";
import { buildTypedMeta, type AnswerMeta } from "@/lib/answerTiming";
import type { InterviewQuestion } from "@/types/interview";

const INTRO =
  "Hello, I'm your Klyro interviewer. Please answer naturally, just as you would in a real interview. Let's begin.";
const OUTRO =
  "That's the end of today's interview. Thank you for practicing with Klyro. I am preparing your report now.";

const KIND_LABEL: Record<string, string> = {
  follow_up: "Follow-up",
  project_defense: "Project deep-dive",
};

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** Wait for browser voices, but never longer than ~1s (some browsers never fire the event). */
function waitForVoices(): Promise<void> {
  return new Promise((resolve) => {
    if (window.speechSynthesis.getVoices().length) return resolve();
    const done = () => resolve();
    window.speechSynthesis.onvoiceschanged = done;
    setTimeout(done, 1000);
  });
}

export default function InterviewPage() {
  const params = useParams();
  const router = useRouter();
  const interviewId = params.id as string;
  const { browserSupportsSpeechRecognition } = useSpeechRecognition();

  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [question, setQuestion] = useState<InterviewQuestion | null>(null);
  const [displayText, setDisplayText] = useState("");
  const [currentWord, setCurrentWord] = useState(-1);
  const [ended, setEnded] = useState(false);
  const [settings, setSettings] = useState<InterviewSettings>(DEFAULT_SETTINGS);
  const [typing, setTyping] = useState(false);
  const [typedAnswer, setTypedAnswer] = useState("");

  const highlightTimer = useRef<NodeJS.Timeout | null>(null);
  const loadStarted = useRef(false);
  const submitting = useRef(false);
  const settingsRef = useRef<InterviewSettings>(DEFAULT_SETTINGS);
  // When a typed answer could start (question finished being spoken).
  const typedStartAt = useRef<number | null>(null);

  const typingMode = typing || !browserSupportsSpeechRecognition;

  useEffect(() => {
    if (typingMode && question && !streaming && !processing && typedStartAt.current === null) {
      typedStartAt.current = Date.now();
    }
  }, [typingMode, question, streaming, processing]);

  const stopHighlight = () => {
    if (highlightTimer.current) clearInterval(highlightTimer.current);
    setCurrentWord(-1);
  };

  const startHighlight = (text: string) => {
    const words = text.trim().split(/\s+/);
    const interval = (60 * 1000) / (170 * settingsRef.current.voiceSpeed);
    let index = 0;
    if (highlightTimer.current) clearInterval(highlightTimer.current);
    setCurrentWord(0);
    highlightTimer.current = setInterval(() => {
      index++;
      if (index >= words.length) {
        stopHighlight();
        return;
      }
      setCurrentWord(index);
    }, interval);
  };

  const speak = useCallback(async (text: string) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    await waitForVoices();

    await new Promise<void>((resolve) => {
      const utterance = new SpeechSynthesisUtterance(text);
      const voices = window.speechSynthesis.getVoices();
      utterance.voice =
        voices.find((v) => v.name.includes("Female") && v.lang.startsWith("en")) ||
        voices.find((v) => v.lang === "en-US") ||
        voices[0] ||
        null;
      utterance.rate = settingsRef.current.voiceSpeed;
      utterance.lang = "en-US";
      utterance.onstart = () => setStreaming(true);
      const finish = () => {
        setStreaming(false);
        stopHighlight();
        resolve();
      };
      utterance.onend = finish;
      utterance.onerror = finish;
      startHighlight(text);
      window.speechSynthesis.speak(utterance);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const askQuestion = useCallback(
    async (q: InterviewQuestion) => {
      setQuestion(q);
      setDisplayText(q.question);
      await speak(q.question);
      // A typed answer's clock starts once the question has been spoken.
      typedStartAt.current = Date.now();
    },
    [speak],
  );

  const finishInterview = useCallback(async () => {
    ReactSpeechRecognition.stopListening();
    setEnded(true);
    setDisplayText(OUTRO);
    // The report is generated in the background; the report page waits for it.
    await Promise.race([speak(OUTRO), sleep(10000)]);
    router.push(`/dashboard/report/${interviewId}`);
  }, [interviewId, router, speak]);

  useEffect(() => {
    // React StrictMode runs effects twice in development; load only once.
    if (loadStarted.current) return;
    loadStarted.current = true;

    const load = async () => {
      settingsRef.current = loadSettings();
      setSettings(settingsRef.current);

      let first;
      try {
        // Idempotent on the server: returns the current unanswered question
        // when resuming, or the report if the interview is already complete.
        first = await getFirstQuestion(interviewId);
      } catch (error: unknown) {
        toast.error(getErrorMessage(error, "Could not load the interview."));
        router.replace("/dashboard");
        return;
      }

      // Finished interview: the report exists or is being generated (M8.4).
      if (first && (first.overall_score !== undefined || first.report_status)) {
        router.replace(`/dashboard/report/${interviewId}`);
        return;
      }

      setLoading(false);
      await sleep(600);
      setDisplayText(INTRO);
      await speak(INTRO);
      await sleep(500);
      await askQuestion(first);
    };

    void load();

    return () => {
      if (highlightTimer.current) clearInterval(highlightTimer.current);
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, [askQuestion, interviewId, router, speak]);

  const handleSubmit = async (answer: string, meta?: AnswerMeta) => {
    // Only one answer submission may be in flight at a time.
    if (submitting.current || !question || !answer.trim()) return;
    submitting.current = true;
    setProcessing(true);

    try {
      const res = await submitResponse(interviewId, question.question_number, answer.trim(), meta);
      typedStartAt.current = null;
      setProcessing(false);
      setTypedAnswer("");

      if (res.completed || !res.next_question) {
        await finishInterview();
        return;
      }

      await askQuestion(res.next_question);
    } catch (error: unknown) {
      setProcessing(false);
      // The answer is kept server-side; answering again retries evaluation.
      toast.error(getErrorMessage(error, "We couldn't process that answer. Please try again."));
    } finally {
      submitting.current = false;
    }
  };

  if (ended) {
    return (
      <main className="flex min-h-[70vh] items-center justify-center">
        <div className="k-card w-full max-w-xl p-8 text-center sm:p-10">
          <Avatar speaking={streaming} listening={false} />
          <h1 className="mt-6 text-2xl font-semibold">Interview complete</h1>
          <p className="mt-3 text-muted-foreground">Opening your report…</p>
          <Button className="mt-6" onClick={() => router.push(`/dashboard/report/${interviewId}`)}>
            View report now
          </Button>
        </div>
      </main>
    );
  }

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center" role="status">
        <div className="space-y-4 text-center">
          <div className="mx-auto h-12 w-12 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-muted-foreground">Connecting to your interviewer…</p>
        </div>
      </div>
    );
  }

  const kindLabel = question?.kind ? KIND_LABEL[question.kind] : undefined;

  return (
    <main className="mx-auto flex h-full max-w-5xl flex-col gap-3">
      <div className="k-card flex items-center justify-between px-4 py-3 sm:px-6">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-success" aria-hidden />
            <h1 className="truncate text-base font-semibold sm:text-lg">Live interview</h1>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            {question && <span>Question {question.question_number}</span>}
            {question?.skill && <span className="k-chip py-0.5">{question.skill}</span>}
            {kindLabel && <span className="k-chip border-primary/40 py-0.5 text-brand">{kindLabel}</span>}
          </div>
        </div>
        <InterviewTimer />
      </div>

      <div className="grid grid-cols-2 gap-3 md:h-52">
        <div className="k-card flex items-center justify-center p-4">
          <Avatar speaking={streaming} listening={!streaming && !processing} />
        </div>
        <div className="k-card overflow-hidden p-3">
          <CameraPreview />
        </div>
      </div>

      <div className="k-card flex min-h-28 items-center justify-center px-4 py-3 lg:px-10">
        <QuestionText question={displayText} currentWord={currentWord} />
      </div>

      {question?.rationale && !processing && (
        <p className="px-1 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">Why this question: </span>
          {question.rationale}
        </p>
      )}

      {processing ? (
        <div className="k-card flex flex-1 flex-col items-center justify-center py-6" role="status">
          <Waveform />
          <p className="mt-5 text-center font-medium">Evaluating your answer…</p>
        </div>
      ) : typingMode ? (
        <div className="k-card flex flex-1 flex-col gap-3 p-4 sm:p-6">
          {!browserSupportsSpeechRecognition && (
            <p className="text-sm text-muted-foreground">
              Your browser doesn&apos;t support speech recognition. Type your answer instead, or use Chrome or Edge
              for voice.
            </p>
          )}
          <label htmlFor="typed-answer" className="text-sm font-medium">
            Your answer
          </label>
          <textarea
            id="typed-answer"
            rows={5}
            value={typedAnswer}
            onChange={(e) => setTypedAnswer(e.target.value)}
            disabled={streaming}
            className="k-input resize-y"
            placeholder="Type your answer…"
          />
          <div className="flex flex-wrap gap-2">
            <Button
              onClick={() => {
                const now = Date.now();
                handleSubmit(typedAnswer, buildTypedMeta(typedStartAt.current ?? now, now, typedAnswer));
              }}
              disabled={!typedAnswer.trim() || streaming}
            >
              Submit answer
            </Button>
            {browserSupportsSpeechRecognition && (
              <Button variant="outline" onClick={() => setTyping(false)}>
                <Mic className="mr-1 h-4 w-4" /> Answer by voice
              </Button>
            )}
          </div>
        </div>
      ) : (
        <div className="flex flex-1 flex-col gap-2">
          <SpeechRecognitionBox
            disabled={streaming || processing}
            onFinish={handleSubmit}
            autoSubmit={settings.autoSubmit}
            silenceDuration={settings.silenceDuration}
          />
          <button
            type="button"
            onClick={() => {
              ReactSpeechRecognition.stopListening();
              setTyping(true);
            }}
            className="inline-flex items-center gap-1.5 self-start px-1 text-xs text-muted-foreground hover:text-foreground"
          >
            <Keyboard className="h-3.5 w-3.5" /> Type instead
          </button>
        </div>
      )}
    </main>
  );
}
