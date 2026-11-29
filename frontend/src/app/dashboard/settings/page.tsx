"use client";

import { useState } from "react";
import { Camera, Mic, Monitor, Moon, Sun, Volume2 } from "lucide-react";
import { useTheme } from "next-themes";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { useMounted } from "@/hooks/useMounted";
import { loadSettings, saveSettings, type InterviewSettings } from "@/lib/settings";
import { cn } from "@/lib/utils";

const THEME_OPTIONS = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
] as const;

function SettingsForm() {
  const { theme, setTheme } = useTheme();
  // Safe to read localStorage here: this component only renders after mount.
  const [settings, setSettings] = useState<InterviewSettings>(() => loadSettings());

  const update = <K extends keyof InterviewSettings>(key: K, value: InterviewSettings[K]) =>
    setSettings((prev) => ({ ...prev, [key]: value }));

  const save = () => {
    saveSettings(settings);
    toast.success("Settings saved.");
  };

  return (
    <main className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 text-muted-foreground">Configure your interview experience.</p>
      </div>

      <section className="k-card p-6" aria-labelledby="appearance-heading">
        <h2 id="appearance-heading" className="text-lg font-semibold">
          Appearance
        </h2>
        <div className="mt-4 flex flex-wrap gap-2" role="radiogroup" aria-label="Theme">
          {THEME_OPTIONS.map(({ value, label, icon: Icon }) => (
            <Button
              key={value}
              role="radio"
              aria-checked={theme === value}
              variant={theme === value ? "default" : "outline"}
              onClick={() => setTheme(value)}
              className="h-9 px-4"
            >
              <Icon className="mr-1.5 h-4 w-4" />
              {label}
            </Button>
          ))}
        </div>
      </section>

      <section className="k-card space-y-6 p-6" aria-labelledby="interview-heading">
        <h2 id="interview-heading" className="text-lg font-semibold">
          Interview
        </h2>

        <div>
          <label htmlFor="voice-speed" className="mb-2 flex items-center gap-2 font-medium">
            <Volume2 className="h-4 w-4 text-brand" />
            Interviewer voice speed
          </label>
          <input
            id="voice-speed"
            type="range"
            min={0.5}
            max={2}
            step={0.1}
            value={settings.voiceSpeed}
            onChange={(e) => update("voiceSpeed", Number(e.target.value))}
            className="w-full accent-primary"
          />
          <p className="mt-1 text-sm text-muted-foreground">{settings.voiceSpeed.toFixed(1)}×</p>
        </div>

        <div className="flex items-center justify-between gap-6">
          <div>
            <label htmlFor="auto-submit" className="font-medium">
              Auto-submit
            </label>
            <p className="text-sm text-muted-foreground">Submit your answer automatically after a pause.</p>
          </div>
          <input
            id="auto-submit"
            type="checkbox"
            checked={settings.autoSubmit}
            onChange={() => update("autoSubmit", !settings.autoSubmit)}
            className="h-5 w-5 accent-primary"
          />
        </div>

        <div className={cn(!settings.autoSubmit && "opacity-50")}>
          <label htmlFor="silence" className="font-medium">
            Pause before auto-submit
          </label>
          <select
            id="silence"
            disabled={!settings.autoSubmit}
            className="k-input mt-2"
            value={settings.silenceDuration}
            onChange={(e) => update("silenceDuration", Number(e.target.value))}
          >
            {[2, 3, 4, 5].map((s) => (
              <option key={s} value={s}>
                {s} seconds
              </option>
            ))}
          </select>
        </div>
      </section>

      <section className="k-card p-6" aria-labelledby="devices-heading">
        <h2 id="devices-heading" className="text-lg font-semibold">
          Devices
        </h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {[
            { icon: Mic, title: "Microphone", text: "Your browser asks for permission before the interview starts." },
            {
              icon: Camera,
              title: "Camera",
              text: "Used only for a local self-view. Video is never recorded or uploaded.",
            },
          ].map(({ icon: Icon, title, text }) => (
            <div key={title} className="rounded-xl bg-secondary p-4">
              <Icon className="mb-2 h-5 w-5 text-brand" />
              <h3 className="font-medium">{title}</h3>
              <p className="mt-1 text-sm text-muted-foreground">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <Button onClick={save} className="h-10 px-6">
        Save settings
      </Button>
    </main>
  );
}

export default function SettingsPage() {
  const mounted = useMounted();
  if (!mounted) return null;
  return <SettingsForm />;
}
