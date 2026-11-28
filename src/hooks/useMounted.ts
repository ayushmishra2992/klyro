"use client";

import { useSyncExternalStore } from "react";

const subscribe = () => () => {};

/** True only after hydration on the client (false during SSR). */
export function useMounted(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
}
