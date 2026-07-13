"use client";

import { useEffect, useRef } from "react";

export default function CameraPreview() {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    let stream: MediaStream;

    const startCamera = async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: true,
        });

        if (videoRef.current) {
          videoRef.current.srcObject = stream;
        }
      } catch (err) {
        console.error(err);
      }
    };

    startCamera();

    return () => {
      stream?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  return (
    <div className="h-full w-full flex items-center justify-center  ">
      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className="
  h-40
  w-65

  scale-x-[-1]
  object-cover

  rounded-[10px]

  border-2
  border-primary/90

  bg-primary/5

  shadow-[0_0_25px_rgba(0,169,165,0.15)]


"
      />
    </div>
  );
}
