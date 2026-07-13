"use client";

import { useEffect, useState } from "react";

import { Moon, Sun, Mic, Camera, Volume2 } from "lucide-react";

import { useTheme } from "next-themes";

import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();

  const [voiceSpeed, setVoiceSpeed] = useState(1);

  const [autoSubmit, setAutoSubmit] = useState(true);

  const [silenceDuration, setSilenceDuration] = useState(4);

  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("nr-settings");

    if (saved) {
      const data = JSON.parse(saved);

      setVoiceSpeed(data.voiceSpeed ?? 1);
      setAutoSubmit(data.autoSubmit ?? true);
      setSilenceDuration(data.silenceDuration ?? 4);
    }

    setMounted(true);
  }, []);

  const save = () => {
    localStorage.setItem(
      "nr-settings",
      JSON.stringify({
        voiceSpeed,
        autoSubmit,
        silenceDuration,
      }),
    );

    toast.success("Settings saved successfully.");
  };
  if (!mounted) return null;
  return (
    <main className="mx-auto max-w-5xl space-y-8">
      <div>
        <h1 className="text-4xl font-bold">Settings</h1>

        <p className="text-muted-foreground">
          Configure your interview experience.
        </p>
      </div>

      {/* Appearance */}

      <div className="rounded-3xl border border-border bg-card p-8">
        <h2 className="mb-6 text-2xl font-semibold">Appearance</h2>

        <div className="flex gap-4">
          <Button
            variant={theme === "light" ? "default" : "outline"}
            onClick={() => setTheme("light")}
            className={`
    transition-all
    ${
      theme === "light"
        ? "bg-primary text-white hover:bg-primary/90 "
        : " hover:bg-secondary dark:border-white/50"
    }
  `}
          >
            <Sun className="mr-1 h-3 w-3" />
            Light
          </Button>

          <Button
            variant={theme === "dark" ? "default" : "outline"}
            onClick={() => setTheme("dark")}
            className="dark:border-white/50 "
          >
            <Moon className="mr-1 h-4 w-4" />
            Dark
          </Button>

          <Button
            variant={theme === "system" ? "default" : "outline"}
            onClick={() => setTheme("system")}
            className={`
    transition-all
    ${
      theme === "system"
        ? "bg-primary text-white hover:bg-primary/90 "
        : " hover:bg-secondary dark:border-white/50"
    }
  `}
          >
            System
          </Button>
        </div>
      </div>

      {/* Interview */}

      <div className="rounded-3xl border border-border bg-card p-8">
        <h2 className="mb-8 text-2xl font-semibold">Interview</h2>

        <div className="space-y-8">
          <div>
            <div className="mb-2 flex items-center gap-2">
              <Volume2 className="h-5 w-5 text-primary" />

              <label className="font-medium">Voice Speed</label>
            </div>

            <input
              type="range"
              min={0.5}
              max={2}
              step={0.1}
              value={voiceSpeed}
              onChange={(e) => setVoiceSpeed(Number(e.target.value))}
              className="w-full"
            />

            <p className="mt-2 text-sm text-muted-foreground">{voiceSpeed}x</p>
          </div>

          <div className="flex items-center justify-between pr-12">
            <div>
              <p className="font-medium">Auto Submit</p>

              <p className="text-sm text-muted-foreground">
                Automatically submit after silence.
              </p>
            </div>

            <input
              type="checkbox"
              checked={autoSubmit}
              className="h-5 w-5 rounded border border-border bg-background accent-primary"
              onChange={() => setAutoSubmit(!autoSubmit)}
            />
          </div>

          <div>
            <label className="font-medium">Silence Duration</label>

            <select
              className="mt-3 w-full rounded-xl border border-border bg-background p-3 "
              value={silenceDuration}
              onChange={(e) => setSilenceDuration(Number(e.target.value))}
            >
              <option value={2}>2 Seconds</option>

              <option value={3}>3 Seconds</option>

              <option value={4}>4 Seconds</option>

              <option value={5}>5 Seconds</option>
            </select>
          </div>
        </div>
      </div>

      {/* Devices */}

      <div className="rounded-3xl border border-border bg-card p-8">
        <h2 className="mb-8 text-2xl font-semibold">Devices</h2>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl bg-secondary/20 p-6">
            <Mic className="mb-3 text-primary" />

            <h3 className="font-semibold">Microphone</h3>

            <p className="mt-2 text-sm text-muted-foreground">
              Browser will request permission before interview.
            </p>
          </div>

          <div className="rounded-2xl bg-secondary/20 p-6">
            <Camera className="mb-3 text-primary" />

            <h3 className="font-semibold">Camera</h3>

            <p className="mt-2 text-sm text-muted-foreground">
              Browser will request permission before interview.
            </p>
          </div>
        </div>
      </div>

      <Button size="lg" onClick={save} className="text-white">
        Save Settings
      </Button>
    </main>
  );
}
