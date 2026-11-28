export const STORAGE = {
  ACCESS_TOKEN: "access_token",
  REFRESH_TOKEN: "refresh_token",
  THEME: "theme",
} as const;

/**
 * Keys that belong to a signed-in session and must be cleared on login and
 * logout. Includes legacy cache keys written by earlier versions of the app.
 */
export const SESSION_KEYS = [
  STORAGE.ACCESS_TOKEN,
  STORAGE.REFRESH_TOKEN,
  "token",
  "resume-analysis",
  "job-analysis",
  "skill-gap",
  "interview-preview",
] as const;
