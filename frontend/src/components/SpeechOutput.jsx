
import React, { useEffect, useState } from "react";

import {
  Volume2,
  Pause,
  Play,
  Square,
  WandSparkles
} from "lucide-react";

import { normalizeRecognizedText } from "../utils/textProcessor";

const LANGUAGE_CODES = {
  en: "en-IN",
  hi: "hi-IN",
  te: "te-IN",
  ta: "ta-IN",
  other: "en-IN"
};

export default function SpeechOutput({
  transcript,
  setTranscript,
  language,
  autoSpeakKey = 0
}) {
  const [voices, setVoices] = useState([]);
  const [selectedVoice, setSelectedVoice] = useState("");
  const [speechStatus, setSpeechStatus] = useState("idle");
  const [rate, setRate] = useState(1);
  const [error, setError] = useState("");

  const languageCode = LANGUAGE_CODES[language] || "en-IN";

  useEffect(() => {
    if (!("speechSynthesis" in window)) {
      setError("Speech synthesis is not supported in this browser.");
      return;
    }

    const loadVoices = () => {
      const available = window.speechSynthesis.getVoices();

      setVoices(available);

      const matching = available.find(
        (voice) =>
          voice.lang.toLowerCase() === languageCode.toLowerCase()
      );

      if (matching) {
        setSelectedVoice(matching.name);
      }
    };

    loadVoices();

    window.speechSynthesis.addEventListener(
      "voiceschanged",
      loadVoices
    );

    return () => {
      window.speechSynthesis.removeEventListener(
        "voiceschanged",
        loadVoices
      );

      window.speechSynthesis.cancel();
    };
  }, [languageCode]);

  function prepareText() {
    const formatted = normalizeRecognizedText(transcript);

    setTranscript(formatted);
    setError("");
  }

  function speak() {
    if (!transcript.trim()) {
      setError("No recognised sentence is available.");
      return;
    }

    if (!("speechSynthesis" in window)) {
      setError("Speech synthesis is unavailable.");
      return;
    }

    window.speechSynthesis.cancel();

    const formatted = normalizeRecognizedText(transcript);

    const utterance = new SpeechSynthesisUtterance(formatted);

    utterance.lang = languageCode;
    utterance.rate = rate;
    utterance.pitch = 1;

    const voice = voices.find(
      (item) => item.name === selectedVoice
    );

    if (voice) {
      utterance.voice = voice;
    }

    utterance.onstart = () => {
      setSpeechStatus("speaking");
      setError("");
    };

    utterance.onend = () => {
      setSpeechStatus("idle");
    };

    utterance.onerror = (event) => {
      setSpeechStatus("idle");
      setError(`Speech error: ${event.error}`);
    };

    window.speechSynthesis.speak(utterance);
  }

  // Automatically speak every newly recognised sentence.
  useEffect(() => {
    if (autoSpeakKey > 0 && transcript.trim()) {
      speak();
    }
  }, [autoSpeakKey]);

  function pauseSpeech() {
    window.speechSynthesis.pause();
    setSpeechStatus("paused");
  }

  function resumeSpeech() {
    window.speechSynthesis.resume();
    setSpeechStatus("speaking");
  }

  function stopSpeech() {
    window.speechSynthesis.cancel();
    setSpeechStatus("idle");
  }

  const matchingVoices = voices.filter(
    (voice) =>
      voice.lang.toLowerCase().startsWith(
        languageCode.slice(0, 2).toLowerCase()
      )
  );

  return (
    <section className="panel speech-output">
      <p className="eyebrow">03 / GENERATED AUDIO</p>

      <h2>Reconstructed sentence</h2>

      <textarea
        value={transcript}
        onChange={(event) => setTranscript(event.target.value)}
        placeholder="Your recognised sentence will appear here..."
        rows={4}
      />

      <button
        className="button secondary full"
        onClick={prepareText}
        disabled={!transcript.trim()}
      >
        <WandSparkles size={17} />
        Format sentence
      </button>

      <div className="voice-settings">
        <label>
          <span>Voice</span>

          <select
            value={selectedVoice}
            onChange={(event) =>
              setSelectedVoice(event.target.value)
            }
          >
            <option value="">Browser default</option>

            {matchingVoices.map((voice) => (
              <option key={voice.name} value={voice.name}>
                {voice.name} ({voice.lang})
              </option>
            ))}
          </select>
        </label>

        <label>
          <span>Speaking speed: {rate.toFixed(1)}x</span>

          <input
            type="range"
            min="0.7"
            max="1.3"
            step="0.1"
            value={rate}
            onChange={(event) =>
              setRate(Number(event.target.value))
            }
          />
        </label>
      </div>

      <div className="speech-controls">
        <button
          className="button primary"
          onClick={speak}
          disabled={!transcript.trim()}
        >
          <Volume2 size={17} />
          Speak
        </button>

        {speechStatus === "speaking" ? (
          <button
            className="button secondary"
            onClick={pauseSpeech}
          >
            <Pause size={17} />
            Pause
          </button>
        ) : speechStatus === "paused" ? (
          <button
            className="button secondary"
            onClick={resumeSpeech}
          >
            <Play size={17} />
            Resume
          </button>
        ) : null}

        <button
          className="button secondary"
          onClick={stopSpeech}
          disabled={speechStatus === "idle"}
        >
          <Square size={15} />
          Stop
        </button>
      </div>

      <p className="muted small">
        {matchingVoices.length > 0
          ? `${matchingVoices.length} matching browser voice(s) available.`
          : `No ${languageCode} voice detected. Browser default may be used.`}
      </p>

      {error && (
        <p className="inline-warning">{error}</p>
      )}
    </section>
  );
}

