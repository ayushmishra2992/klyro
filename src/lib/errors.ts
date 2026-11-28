/**
 * Extract a human-readable message from an axios/FastAPI error.
 *
 * FastAPI returns either `{ detail: "text" }` (HTTPException) or
 * `{ detail: [{ msg: "text", ... }] }` (validation errors). Some legacy
 * endpoints return `{ message: "text" }`.
 */
export function getErrorMessage(error: unknown, fallback = "Something went wrong."): string {
  const data = (error as { response?: { data?: unknown } })?.response?.data as
    | { detail?: unknown; message?: unknown }
    | undefined;

  if (data) {
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && typeof data.detail[0]?.msg === "string") {
      return data.detail[0].msg;
    }
    if (typeof data.message === "string") return data.message;
  }
  return fallback;
}

export function getErrorStatus(error: unknown): number | undefined {
  return (error as { response?: { status?: number } })?.response?.status;
}
