"use client";

import { useEffect, useRef } from "react";

/**
 * Local self-view only. The stream is attached to a <video> element and is
 * never recorded, stored or sent anywhere.
 */
export default function CameraPreview() {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    let stream: MediaStream | undefined;
    let cancelled = false;

    navigator.mediaDevices
      ?.getUserMedia({ video: true })
      .then((s) => {
        if (cancelled) {
          s.getTracks().forEach((t) => t.stop());
          return;
        }
        stream = s;
        if (videoRef.current) videoRef.current.srcObject = s;
      })
      .catch(() => undefined);

    return () => {
      cancelled = true;
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  return (
    <div className="flex h-full w-full items-center justify-center">
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        aria-label="Your camera (self-view, not recorded)"
        className="h-40 w-full max-w-64 scale-x-[-1] rounded-xl border border-border bg-secondary object-cover"
      />
    </div>
  );
}
