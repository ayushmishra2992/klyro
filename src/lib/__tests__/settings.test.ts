import { describe, expect, it } from "vitest";
import {
  DEFAULT_SETTINGS,
  LEGACY_SETTINGS_KEY,
  SETTINGS_KEY,
  loadSettings,
  parseSettings,
  saveSettings,
} from "@/lib/settings";

function memoryStorage(initial: Record<string, string> = {}) {
  const data = { ...initial };
  return {
    data,
    getItem: (k: string) => (k in data ? data[k] : null),
    setItem: (k: string, v: string) => {
      data[k] = v;
    },
  };
}

describe("settings", () => {
  it("returns defaults when nothing is stored", () => {
    expect(loadSettings(memoryStorage())).toEqual(DEFAULT_SETTINGS);
  });

  it("falls back to the legacy NextRoundAI key", () => {
    const storage = memoryStorage({
      [LEGACY_SETTINGS_KEY]: JSON.stringify({ voiceSpeed: 1.5, autoSubmit: false, silenceDuration: 3 }),
    });
    expect(loadSettings(storage)).toEqual({ voiceSpeed: 1.5, autoSubmit: false, silenceDuration: 3 });
  });

  it("prefers the new key over the legacy one", () => {
    const storage = memoryStorage({
      [LEGACY_SETTINGS_KEY]: JSON.stringify({ voiceSpeed: 1.5 }),
      [SETTINGS_KEY]: JSON.stringify({ voiceSpeed: 0.8 }),
    });
    expect(loadSettings(storage).voiceSpeed).toBe(0.8);
  });

  it("survives corrupt JSON and clamps out-of-range values", () => {
    expect(loadSettings(memoryStorage({ [SETTINGS_KEY]: "{oops" }))).toEqual(DEFAULT_SETTINGS);
    expect(parseSettings({ voiceSpeed: 9, silenceDuration: 0, autoSubmit: "yes" })).toEqual({
      voiceSpeed: 2,
      silenceDuration: 2,
      autoSubmit: true,
    });
  });

  it("saves under the new key", () => {
    const storage = memoryStorage();
    saveSettings({ voiceSpeed: 1.2, autoSubmit: true, silenceDuration: 5 }, storage);
    expect(JSON.parse(storage.data[SETTINGS_KEY])).toEqual({ voiceSpeed: 1.2, autoSubmit: true, silenceDuration: 5 });
  });
});
