"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { getFirstQuestion, submitResponse } from "@/services/question";
import Waveform from "@/components/interview/Waveform";
import SpeechRecognitionBox from "@/components/interview/SpeechRecognition";
import CameraPreview from "@/components/interview/CameraPreview";
import Avatar from "@/components/interview/Avatar";
import ReactSpeechRecognition, {
  useSpeechRecognition,
} from "react-speech-recognition";
import InterviewTimer from "@/components/interview/InterviewTimer";
import QuestionText from "@/components/interview/QuestionText";

export default function InterviewPage() {
  const params = useParams();
  const router = useRouter();
  const interviewId = params.id as string;
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [question, setQuestion] = useState<any>(null);
  const [displayQuestion, setDisplayQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [currentWord, setCurrentWord] = useState(-1);
  const [introDone, setIntroDone] = useState(false);
  const [interviewEnded, setInterviewEnded] = useState(false);
  const [redirectSeconds, setRedirectSeconds] = useState(8);
  const [outroMessage, setOutroMessage] = useState(
    "Generating your interview report...",
  );
  const [voiceSpeed, setVoiceSpeed] = useState(1);
  const [autoSubmit, setAutoSubmit] = useState(true);
  const [silenceDuration, setSilenceDuration] = useState(4);
  const highlightTimer = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    loadQuestion();
  }, []);

  useEffect(() => {
    const saved = localStorage.getItem("nr-settings");
    if (!saved) return;
    const data = JSON.parse(saved);

    setVoiceSpeed(data.voiceSpeed ?? 1);
    setAutoSubmit(data.autoSubmit ?? true);
    setSilenceDuration(data.silenceDuration ?? 4);
  }, []);

  const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

  function simulateHighlight(text: string) {
    const words = text.trim().split(/\s+/);
    const totalWords = words.length;
    // Approximate words per minute
    const wordsPerMinute = 170 * voiceSpeed;
    const totalDuration = (totalWords / wordsPerMinute) * 60 * 1000;
    const interval = totalDuration / totalWords;
    let index = 0;
    if (highlightTimer.current) {
      clearInterval(highlightTimer.current);
    }
    setCurrentWord(0);

    highlightTimer.current = setInterval(() => {
      index++;
      if (index >= totalWords) {
        clearInterval(highlightTimer.current!);
        setCurrentWord(-1);
        return;
      }
      setCurrentWord(index);
    }, interval);
  }

  async function speak(text: string) {
    return new Promise<void>(async (resolve) => {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);

      await new Promise((r) => {
        if (window.speechSynthesis.getVoices().length) return r(null);

        window.speechSynthesis.onvoiceschanged = () => r(null);
      });

      const voices = window.speechSynthesis.getVoices();

      utterance.voice =
        voices.find((v) => v.name.includes("Female")) ||
        voices.find((v) => v.lang === "en-US") ||
        voices[0];
      utterance.rate = voiceSpeed;
      utterance.pitch = 1;
      utterance.volume = 1;
      utterance.lang = "en-US";
      utterance.onstart = () => {
        setStreaming(true);
      };
      // console.log("Voice:", utterance.voice?.name);

      utterance.onend = () => {
        setStreaming(false);
        setCurrentWord(-1);

        if (highlightTimer.current) {
          clearInterval(highlightTimer.current);
        }

        setCurrentWord(-1);

        if (introDone) {
          ReactSpeechRecognition.startListening({
            continuous: true,
            language: "en-US",
          });
        }

        resolve();
      };
      simulateHighlight(text);
      window.speechSynthesis.speak(utterance);
    });
  }
  const finishInterview = async () => {
    // Stop Speech Recognition
    ReactSpeechRecognition.stopListening();
    // Stop any AI speech
    window.speechSynthesis.cancel();
    setInterviewEnded(true);

    await speak(
      "That's it for today's interview. Thank you for interviewing with NextRound AI. I am now generating your personalized interview report. You will be redirected to the score page shortly.",
    );
  };

  const streamQuestion = async (text: string) => {
    // turning off streaming
    setDisplayQuestion(text);
    await speak(text);

    // streaming  on code
    // setDisplayQuestion("");
    // speak(text);
    // for (let i = 0; i < text.length; i++) {
    //   await sleep(18);
    //   setDisplayQuestion((prev) => prev + text[i]);
    // }
  };

  const loadQuestion = async () => {
    await sleep(1000);

    const res = await getFirstQuestion(interviewId);
    setQuestion(res);
    setLoading(false);

    await sleep(1000);
    const intro =
      "Hello. Welcome to NextRound AI. I will be conducting your interview today. Please answer naturally just like you would answer a real interviewer. Let's begin.";

    setDisplayQuestion(intro);

    await speak(intro);

    setIntroDone(true);
    await sleep(800);

    await streamQuestion(res.question);
    setLoading(false);
  };

  const handleSubmit = async (answer: string) => {
    setProcessing(true);

    try {
      const res = await submitResponse(
        interviewId,
        question.question_number,
        answer,
      );

      setProcessing(false);

      // Interview finished
      if (!res.next_question) {
        await finishInterview();
        return;
      }

      setQuestion(res.next_question);
      setAnswer("");

      await streamQuestion(res.next_question.question);
    } catch (error) {
      console.error(error);
      setProcessing(false);
    }
  };

  useEffect(() => {
    if (!interviewEnded) return;

    const messages = [
      "Analyzing your responses...",
      "Evaluating technical skills...",
      "Calculating interview score...",
      "Preparing personalized feedback...",
    ];

    let messageIndex = 0;

    const messageTimer = setInterval(() => {
      messageIndex++;

      if (messageIndex < messages.length) {
        setOutroMessage(messages[messageIndex]);
      }
    }, 2000);

    const countdown = setInterval(() => {
      setRedirectSeconds((prev) => {
        if (prev <= 1) {
          clearInterval(countdown);
          clearInterval(messageTimer);

          router.push(`/dashboard/report/${interviewId}`);
          return 0;
        }

        return prev - 1;
      });
    }, 1000);

    return () => {
      clearInterval(countdown);
      clearInterval(messageTimer);
    };
  }, [interviewEnded]);

  if (interviewEnded) {
    return (
      <main className="flex h-screen- items-center justify-center bg-background">
        <div className="w-full max-w-2xl rounded-3xl border border-border bg-card p-10 text-center">
          <Avatar speaking listening={false} />

          <h1 className="mt-8 text-3xl font-bold">Interview Completed</h1>

          <p className="mt-5 text-muted-foreground">
            Thank you for interviewing with NextRound AI.
          </p>

          <p className="mt-2 text-muted-foreground">
            Your interview report is being generated.
          </p>

          <div className="mt-10 flex justify-center">
            <div className="flex h-24 w-24 items-center justify-center rounded-full bg-primary/10">
              <span className="text-4xl font-bold">{redirectSeconds}</span>
            </div>
          </div>

          <p className="mt-6 text-sm text-muted-foreground">Redirecting...</p>
        </div>
      </main>
    );
  }

  if (loading)
    return (
      <div className="flex h-full overflow-hidden items-center justify-center">
        <div className="space-y-5">
          <div className="mx-auto h-16 w-16 animate-spin rounded-full border-4 border-primary border-t-transparent" />

          <p className="text-center text-muted-foreground">
            Connecting to interviewer...
          </p>
        </div>
      </div>
    );

  return (
    <main
      className="
    h-full F
    
    overflow-hidden
    

    border
    border-border

    bg-background

    shadow-[0_10px_30px_rgba(2,43,58,0.08)]

    p-3

    flex
    flex-col
  "
    >
      {/* Header */}

      <div
        className="
    mb-3

    flex
    items-center
    justify-between

    rounded-2xl

    border
    border-border

    bg-card

    px-4
    py-3

    shadow-sm

    sm:px-6
  "
      >
        {/* Left */}

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-3">
            <span className="h-2 w-2 shrink-0 animate-pulse rounded-full bg-green-500" />

            <h1 className="truncate text-sm font-bold sm:text-xl">
              Online Interview
            </h1>
          </div>

          <p className=" truncate text-xs text-muted-foreground sm:text-sm">
            AI Interview Session
          </p>
        </div>

        {/* Right */}

        <div className="shrink-0 mr-3">
          <InterviewTimer />
        </div>
      </div>

      {/* Main */}

      <div
        className="
    flex
    flex-1
    flex-col

    gap-3

    overflow-hidden
  "
      >
        {/* Avatar + Camera */}

        <div
          className="
      
        grid

    gap-3

    grid-cols-2

    md:grid-cols-2

    md:h-52
      
    "
        >
          {/* Avatar */}

          <div
            className="
flex

items-center
justify-center

rounded-2xl

border
border-border

bg-card

p-4

shadow-md
"
          >
            <Avatar
              speaking={streaming}
              listening={!streaming && !processing}
            />
          </div>

          {/* Camera */}

          <div
            className="
overflow-hidden

rounded-2xl

border
border-border

bg-card

p-3

shadow-md
"
          >
            <CameraPreview />
          </div>
        </div>

        {/* Question */}

        <div
          className="
flex

min-h-28



items-center
justify-center

border
border-border

bg-card
z-0 
px-4
py-2

lg:px-10
"
        >
          <QuestionText question={displayQuestion} currentWord={currentWord} />
        </div>

        {/* Transcript */}

        {!processing && (
          <SpeechRecognitionBox
            disabled={streaming || processing}
            onFinish={handleSubmit}
            autoSubmit={autoSubmit}
            silenceDuration={silenceDuration}
          />
        )}

        {processing && (
          <div
            className="
    flex
    flex-1

    flex-col

    items-center
    justify-center

    rounded-2xl

    border
    border-border

    bg-card

    py-6
  "
          >
            {/* <Avatar speaking listening={false} /> */}

            <div className="">
              <Waveform />
            </div>
            <p className="mt-5 text-center font-medium">
              Preparing your next question...
            </p>
          </div>
        )}
      </div>
    </main>
  );
}
