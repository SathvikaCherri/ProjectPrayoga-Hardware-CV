import React, { useEffect, useRef, useState } from "react";
import { useFaceLandmarker } from "../hooks/useFaceLandmarker";

const LIPS = [
  78, 191, 80, 81, 82, 13,
  312, 311, 310, 415, 308,
  324, 318, 402, 317, 14,
  87, 178, 88, 95
];

const CALIBRATION_FRAMES = 45;
const START_CONFIRM_MS = 120;
const END_SILENCE_MS = 1000;

// Adjust these only after testing the detector.
const MIN_OPENING_CHANGE = 0.018;
const MIN_MOTION = 0.0018;

function distance(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function median(values) {
  if (!values.length) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}

function classifyMouth(ratio, baseline) {
  const change = Math.max(0, ratio - baseline);

  if (change < 0.015) return "CLOSED";
  if (change < 0.055) return "SLIGHTLY OPEN";
  if (change < 0.12) return "MODERATELY OPEN";
  return "WIDE OPEN";
}

export default function FaceOverlay({ videoRef, active, onMetrics }) {
  const canvasRef = useRef(null);
  const lastVideoTime = useRef(-1);

  const [faceFound, setFaceFound] = useState(false);
  const [modelError, setModelError] = useState("");
  const [mouthState, setMouthState] = useState("WAITING");

  const { landmarkerRef, ready, error } =
    useFaceLandmarker(videoRef, active);

  useEffect(() => {
    setModelError(error);
  }, [error]);

  useEffect(() => {
    if (!active || !ready) {
      setFaceFound(false);
      setMouthState("WAITING");
      onMetrics?.(null);
      return undefined;
    }

    let frameId;
    let previous = null;

    let calibrationValues = [];
    let baseline = null;
    let calibrationCount = 0;

    let smoothedRatio = 0;
    let smoothedMotion = 0;
    let smoothedOpening = 0;
    let smoothedWidth = 0;

    let activityStartedAt = null;
    let lastActivityAt = null;
    let isSpeaking = false;
    let utteranceEnded = false;

    const draw = () => {
      const video = videoRef.current;
      const canvas = canvasRef.current;

      if (!video || !canvas || video.readyState < 2) {
        frameId = requestAnimationFrame(draw);
        return;
      }

      const width = video.videoWidth;
      const height = video.videoHeight;

      if (!width || !height) {
        frameId = requestAnimationFrame(draw);
        return;
      }

      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }

      const context = canvas.getContext("2d");
      context.clearRect(0, 0, width, height);

      if (video.currentTime !== lastVideoTime.current) {
        lastVideoTime.current = video.currentTime;

        const result = landmarkerRef.current.detectForVideo(
          video,
          performance.now()
        );

        const landmarks = result.faceLandmarks?.[0];

        if (landmarks) {
          setFaceFound(true);

          const innerOpening = distance(
            landmarks[13],
            landmarks[14]
          );

          const outerOpening = distance(
            landmarks[0],
            landmarks[17]
          );

          const mouthWidth = distance(
            landmarks[61],
            landmarks[291]
          );

          const openingRatio = mouthWidth > 0
            ? (innerOpening * 0.8 + outerOpening * 0.2) / mouthWidth
            : 0;

          smoothedOpening =
            smoothedOpening * 0.7 + innerOpening * 0.3;

          smoothedWidth =
            smoothedWidth * 0.7 + mouthWidth * 0.3;

          smoothedRatio =
            smoothedRatio * 0.7 + openingRatio * 0.3;

          let movement = 0;

          if (previous) {
            const indexes = [13, 14, 61, 291, 78, 308];

            movement = indexes.reduce(
              (sum, index) =>
                sum + distance(landmarks[index], previous[index]),
              0
            ) / indexes.length;

            smoothedMotion =
              smoothedMotion * 0.7 + movement * 0.3;
          }

          previous = landmarks.map((point) => ({
            x: point.x,
            y: point.y
          }));

          const now = performance.now();

          // Calibrate using the user's neutral mouth position.
          if (baseline === null) {
            calibrationValues.push(smoothedRatio);
            calibrationCount += 1;

            if (calibrationCount >= CALIBRATION_FRAMES) {
              baseline = median(calibrationValues);
              calibrationValues = [];
            }
          }

          let phase = "calibrating";
          let activity = false;
          let openingChange = 0;

          if (baseline !== null) {
            openingChange = Math.max(
              0,
              smoothedRatio - baseline
            );

            activity =
              openingChange > MIN_OPENING_CHANGE ||
              smoothedMotion > MIN_MOTION;

            if (activity) {
              lastActivityAt = now;
              utteranceEnded = false;

              if (activityStartedAt === null) {
                activityStartedAt = now;
              }

              if (
                !isSpeaking &&
                now - activityStartedAt >= START_CONFIRM_MS
              ) {
                isSpeaking = true;
              }
            } else {
              activityStartedAt = null;
            }

            if (isSpeaking) {
              if (
                lastActivityAt !== null &&
                now - lastActivityAt >= END_SILENCE_MS
              ) {
                isSpeaking = false;
                utteranceEnded = true;
                lastActivityAt = null;
                phase = "utterance-ended";
              } else {
                phase = "speaking";
              }
            } else if (utteranceEnded) {
              phase = "utterance-ended";
            } else {
              phase = "resting";
            }
          }

          const state = baseline === null
            ? "CALIBRATING"
            : classifyMouth(smoothedRatio, baseline);

          setMouthState(state);

          onMetrics?.({
            mouthOpening: smoothedOpening,
            mouthWidth: smoothedWidth,
            openingRatio: smoothedRatio,
            baseline,
            openingChange,
            innerOpening,
            outerOpening,
            motion: smoothedMotion,
            mouthState: state,
            phase,
            activity,
            calibrationProgress: Math.min(
              100,
              Math.round(
                (calibrationCount / CALIBRATION_FRAMES) * 100
              )
            ),
            timestamp: Date.now()
          });

          // Draw the lip outline.
          context.strokeStyle = "#8b9cff";
          context.lineWidth = 2.5;
          context.beginPath();

          LIPS.forEach((index, position) => {
            const point = landmarks[index];
            const x = point.x * width;
            const y = point.y * height;

            if (position === 0) {
              context.moveTo(x, y);
            } else {
              context.lineTo(x, y);
            }
          });

          context.closePath();
          context.stroke();

          // Draw lip landmarks.
          context.fillStyle = "#d9e0ff";

          for (const index of LIPS) {
            const point = landmarks[index];

            context.beginPath();
            context.arc(
              point.x * width,
              point.y * height,
              2.5,
              0,
              Math.PI * 2
            );
            context.fill();
          }

          // Highlight the central upper and lower lip landmarks.
          context.fillStyle = "#ff7878";

          for (const index of [0, 17]) {
            const point = landmarks[index];

            context.beginPath();
            context.arc(
              point.x * width,
              point.y * height,
              5,
              0,
              Math.PI * 2
            );
            context.fill();
          }
        } else {
          setFaceFound(false);
          setMouthState("NO FACE");

          previous = null;
          calibrationValues = [];
          calibrationCount = 0;
          baseline = null;
          activityStartedAt = null;
          lastActivityAt = null;
          isSpeaking = false;
          utteranceEnded = false;
          smoothedMotion = 0;
          smoothedRatio = 0;

          onMetrics?.(null);
        }
      }

      frameId = requestAnimationFrame(draw);
    };

    frameId = requestAnimationFrame(draw);

    return () => cancelAnimationFrame(frameId);
  }, [active, ready, videoRef, landmarkerRef, onMetrics]);

  let trackingLabel = "LOOKING FOR FACE...";

  if (modelError) {
    trackingLabel = "LANDMARK MODEL UNAVAILABLE";
  } else if (!ready) {
    trackingLabel = "LOADING FACE MODEL...";
  } else if (faceFound) {
    trackingLabel = `FACE TRACKING · ${mouthState}`;
  }

  return (
    <>
      <canvas ref={canvasRef} className="face-overlay" />

      {active && (
        <div className="tracking-chip">
          {trackingLabel}
        </div>
      )}

      {modelError && (
        <p className="inline-warning">{modelError}</p>
      )}
    </>
  );
}
