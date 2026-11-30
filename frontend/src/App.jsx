
import React, {
  useCallback,
  useEffect,
  useRef,
  useState
} from "react";

import {
  Camera,
  CameraOff,
  AudioLines,
  ScanFace
} from "lucide-react";

import { useCamera } from "./hooks/useCamera";
import FaceOverlay from "./components/FaceOverlay";
import StatusCard from "./components/StatusCard";
import SpeechOutput from "./components/SpeechOutput";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi" },
  { code: "te", label: "Telugu" },
  { code: "ta", label: "Tamil" },
  { code: "other", label: "Other / later" }
];

export default function App() {
  const { videoRef, active, error, start, stop } = useCamera();

  const [metrics, setMetrics] = useState(null);
  const [status, setStatus] = useState("idle");
  const [language, setLanguage] = useState("en");
  const [backend, setBackend] = useState("checking");
  const [transcript, setTranscript] = useState("");

  const [modelMessage, setModelMessage] = useState(
    "Start your camera and wait for mouth calibration."
  );

  // Recording references
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const discardRecordingRef = useRef(false);
  const processingRef = useRef(false);
  const languageRef = useRef(language);

  useEffect(() => {
    languageRef.current = language;
  }, [language]);

  // Check backend availability
  useEffect(() => {
    let cancelled = false;

    async function checkBackend() {
      try {
        const response = await fetch("/api/health");

        if (!response.ok) {
          throw new Error("Backend unavailable");
        }

        const result = await response.json();

        if (!cancelled) {
          setBackend(
            result.status === "ok" ? "online" : "offline"
          );
        }
      } catch {
        if (!cancelled) {
          setBackend("offline");
        }
      }
    }

    checkBackend();

    return () => {
      cancelled = true;
    };
  }, []);

  // Upload recorded camera video to AUTO-AVSR
  const uploadRecording = useCallback(
    async (blob, recordedLanguage) => {
      if (!blob || blob.size === 0) {
        setModelMessage(
          "No usable video was recorded. Please try speaking again."
        );
        setStatus("idle");
        return;
      }

      if (recordedLanguage !== "en") {
        setModelMessage(
          "The currently installed AUTO-AVSR checkpoint supports English only."
        );
        setStatus("idle");
        return;
      }

      processingRef.current = true;

      setStatus("processing");

      setModelMessage(
        "Visual utterance captured. Sending video to AUTO-AVSR..."
      );

      try {
        const formData = new FormData();

        const extension = blob.type.includes("mp4")
          ? "mp4"
          : "webm";

        formData.append(
          "file",
          blob,
          `visual-utterance.${extension}`
        );

        const url =
          `/api/recognize-video?language=${encodeURIComponent(
            recordedLanguage
          )}`;

        const response = await fetch(url, {
          method: "POST",
          body: formData
        });

        const result = await response.json();

        if (!response.ok) {
          throw new Error(
            result.detail ||
            result.message ||
            `Recognition failed (${response.status})`
          );
        }

        if (
          result.status === "success" &&
          result.text &&
          result.text.trim()
        ) {
          const recognizedText = result.text.trim();

          setTranscript(recognizedText);

          setModelMessage(
            `Recognition successful: "${recognizedText}"`
          );

          setStatus("success");
        } else {
          setModelMessage(
            result.message ||
            "The model did not return a recognizable sentence."
          );

          setStatus("idle");
        }
      } catch (err) {
        console.error("AUTO-AVSR recognition error:", err);

        setModelMessage(
          `Recognition failed: ${err.message}`
        );

        setStatus("error");
      } finally {
        processingRef.current = false;
      }
    },
    []
  );

  // Start recording when FaceOverlay detects speaking
  const startUtteranceRecording = useCallback(() => {
    if (recorderRef.current) return;

    if (processingRef.current) return;

    if (languageRef.current !== "en") {
      setModelMessage(
        "This AUTO-AVSR checkpoint currently supports English only. Select English to recognize speech."
      );
      return;
    }

    const video = videoRef.current;

    const stream = video?.srcObject;

    if (!stream || !video?.videoWidth) {
      setModelMessage(
        "Camera stream is not ready. Please restart the camera."
      );
      return;
    }

    if (!window.MediaRecorder) {
      setModelMessage(
        "Video recording is not supported by this browser."
      );
      return;
    }

    try {
      // Only the camera video stream is recorded.
      // No microphone is requested or recorded.

      const mimeTypes = [
        "video/webm;codecs=vp9",
        "video/webm;codecs=vp8",
        "video/webm"
      ];

      const mimeType = mimeTypes.find(
        (type) => MediaRecorder.isTypeSupported(type)
      );

      const options = mimeType
        ? {
            mimeType,
            videoBitsPerSecond: 1500000
          }
        : undefined;

      const recorder = new MediaRecorder(
        stream,
        options
      );

      chunksRef.current = [];
      discardRecordingRef.current = false;

      const recordedLanguage = languageRef.current;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onerror = (event) => {
        console.error(
          "Camera recording error:",
          event.error
        );

        setModelMessage(
          "Camera recording failed. Please try again."
        );
      };

      recorder.onstop = async () => {
        recorderRef.current = null;

        if (discardRecordingRef.current) {
          chunksRef.current = [];
          return;
        }

        const blob = new Blob(
          chunksRef.current,
          {
            type: recorder.mimeType || "video/webm"
          }
        );

        chunksRef.current = [];

        await uploadRecording(
          blob,
          recordedLanguage
        );
      };

      recorderRef.current = recorder;

      recorder.start(250);

      setModelMessage(
        "Speaking detected. Recording visual input..."
      );

      setStatus("speaking");

      console.log("AUTO-AVSR: Camera recording started.");

    } catch (err) {
      console.error("Could not start recording:", err);

      recorderRef.current = null;

      setModelMessage(
        `Could not record camera video: ${err.message}`
      );

      setStatus("error");
    }
  }, [videoRef, uploadRecording]);

  // Stop recording when the mouth detector detects the end
  const stopUtteranceRecording = useCallback(
    (discard = false) => {
      const recorder = recorderRef.current;

      if (!recorder) return;

      discardRecordingRef.current = discard;

      if (recorder.state !== "inactive") {
        recorder.stop();

        console.log(
          "AUTO-AVSR: Camera recording stopped."
        );
      }
    },
    []
  );

  // Connect FaceOverlay events to MediaRecorder
  useEffect(() => {
    if (!active) {
      stopUtteranceRecording(true);
      return;
    }

    if (metrics?.phase === "speaking") {
      startUtteranceRecording();
    }

    if (metrics?.phase === "utterance-ended") {
      stopUtteranceRecording(false);
    }

  }, [
    active,
    metrics?.phase,
    startUtteranceRecording,
    stopUtteranceRecording
  ]);

  // Keep the visual status updated without overriding recognition processing.
  const handleMetrics = useCallback((next) => {
    setMetrics(next);

    if (!next) {
      if (!processingRef.current) {
        setStatus("idle");
      }
      return;
    }

    if (processingRef.current) return;

    const statusMap = {
      calibrating: "calibrating",
      resting: "idle",
      speaking: "speaking",
      "utterance-ended": "ended"
    };

    setStatus(
      statusMap[next.phase] || "idle"
    );
  }, []);

  // Clean up recording if the component is removed
  useEffect(() => {
    return () => {
      discardRecordingRef.current = true;

      const recorder = recorderRef.current;

      if (recorder && recorder.state !== "inactive") {
        recorder.stop();
      }
    };
  }, []);

  // Stop camera and discard any incomplete recording
  const stopCamera = useCallback(() => {
    stopUtteranceRecording(true);
    stop();
    setModelMessage(
      "Camera stopped. Start the camera to begin again."
    );
  }, [stop, stopUtteranceRecording]);

  return (
    <main className="shell">

      <header className="topbar">
        <a className="brand" href="/">
          <span className="brand-mark">P</span>

          <span>
            <strong>ProjectPrayogaCV</strong>
            <small>VISUAL SPEECH RECOGNITION</small>
          </span>
        </a>

        <div className="top-meta">
          <span className="privacy-pill">
            <span /> CAMERA ONLY · NO MIC
          </span>

          <span className={`backend-pill ${backend}`}>
            API {backend}
          </span>
        </div>
      </header>

      <section className="hero">
        <p className="eyebrow">
          A NEW WAY TO COMMUNICATE
        </p>

        <h1>
          Let your movements
          <br />
          <em>be heard.</em>
        </h1>

        <p className="hero-copy">
          Camera-based visual speech research.
          Track facial articulation, interpret silent
          mouth movements, and turn recognised text
          into audio.
        </p>
      </section>

      <section className="workspace">

        <div className="panel camera-panel">

          <div className="panel-heading">
            <div>
              <p className="eyebrow">
                01 / VISUAL INPUT
              </p>

              <h2>Camera workspace</h2>
            </div>

            <span className={`live-tag ${active ? "on" : ""}`}>
              {active ? "LIVE" : "OFF"}
            </span>
          </div>

          <div className="video-stage">

            <video
              ref={videoRef}
              autoPlay
              muted
              playsInline
            />

            {!active && (
              <div className="camera-empty">

                <div className="camera-icon">
                  <Camera size={28} />
                </div>

                <strong>
                  Your camera preview will appear here
                </strong>

                <span>
                  Position your face in the centre of the frame.
                </span>

              </div>
            )}

            <FaceOverlay
              videoRef={videoRef}
              active={active}
              onMetrics={handleMetrics}
            />

          </div>

          {error && (
            <div className="error-box">
              {error}
            </div>
          )}

          <div className="camera-actions">

            {!active ? (
              <button
                className="button primary"
                onClick={start}
              >
                <Camera size={17} />
                Start camera
              </button>
            ) : (
              <button
                className="button secondary"
                onClick={stopCamera}
              >
                <CameraOff size={17} />
                Stop camera
              </button>
            )}

            <label className="language-select">
              <span>Recognition language</span>

              <select
                value={language}
                onChange={(event) =>
                  setLanguage(event.target.value)
                }
              >
                {LANGUAGES.map((item) => (
                  <option
                    key={item.code}
                    value={item.code}
                  >
                    {item.label}
                  </option>
                ))}
              </select>
            </label>

          </div>
        </div>

        <aside className="side-column">

          <StatusCard
            status={status}
            metrics={metrics}
          />

          <section className="panel">

            <p className="eyebrow">
              02 / MODEL OUTPUT
            </p>

            <h2>Recognition</h2>

            <div className="prediction-box">
              <AudioLines size={19} />

              <p>{modelMessage}</p>
            </div>

            <div className="muted small">
              {metrics?.phase === "calibrating"
                ? `Calibrating mouth position: ${metrics.calibrationProgress || 0}%`
                : metrics?.phase === "speaking"
                ? "Visual utterance detected. Recording..."
                : metrics?.phase === "utterance-ended"
                ? "Utterance completed. Processing video..."
                : processingRef.current
                ? "AUTO-AVSR is processing your video..."
                : active
                ? "Waiting for visual speech..."
                : "Start your camera to begin recognition."}
            </div>

            <p className="muted small">
              Recognition is triggered automatically
              when mouth movement is detected. The
              recorded video is sent to the AUTO-AVSR
              inference engine.
            </p>

          </section>

          <SpeechOutput
            transcript={transcript}
            setTranscript={setTranscript}
            language={language}
          />

        </aside>
      </section>

      <footer>
        <span>
          PROJECTPRAYOGACV · RESEARCH BUILD 0.3
        </span>

        <span>
          <ScanFace size={14} />
          VISUAL INPUT ONLY
        </span>
      </footer>

    </main>
  );
}
