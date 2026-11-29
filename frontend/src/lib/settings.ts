/** Interview preferences stored in the browser. */

export const SETTINGS_KEY = "klyro-settings";
/** Key used by the original NextRoundAI build; read once as a fallback. */
export const LEGACY_SETTINGS_KEY = "nr-settings";

export interface InterviewSettings {
  voiceSpeed: number;
  autoSubmit: boolean;
  silenceDuration: number;
}

export const DEFAULT_SETTINGS: InterviewSettings = {
  voiceSpeed: 1,
  autoSubmit: true,
  silenceDuration: 4,
};

const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));

/** Validate an untrusted parsed value into settings (bad fields → defaults). */
export function parseSettings(raw: unknown): InterviewSettings {
  const data = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  const speed = Number(data.voiceSpeed);
  const silence = Number(data.silenceDuration);
  return {
    voiceSpeed: Number.isFinite(speed) ? clamp(speed, 0.5, 2) : DEFAULT_SETTINGS.voiceSpeed,
    autoSubmit: typeof data.autoSubmit === "boolean" ? data.autoSubmit : DEFAULT_SETTINGS.autoSubmit,
    silenceDuration: Number.isFinite(silence) ? clamp(Math.round(silence), 2, 5) : DEFAULT_SETTINGS.silenceDuration,
  };
}

type StorageLike = Pick<Storage, "getItem" | "setItem">;

export function loadSettings(storage: StorageLike | undefined = globalThis.localStorage): InterviewSettings {
  if (!storage) return DEFAULT_SETTINGS;
  try {
    const saved = storage.getItem(SETTINGS_KEY) ?? storage.getItem(LEGACY_SETTINGS_KEY);
    return saved ? parseSettings(JSON.parse(saved)) : DEFAULT_SETTINGS;
  } catch {
    return DEFAULT_SETTINGS;
  }
}

export function saveSettings(settings: InterviewSettings, storage: StorageLike = localStorage): void {
  storage.setItem(SETTINGS_KEY, JSON.stringify(parseSettings(settings)));
}
