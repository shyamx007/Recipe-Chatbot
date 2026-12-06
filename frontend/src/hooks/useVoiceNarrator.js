import { useCallback, useEffect, useRef, useState } from "react";

const PREFERRED_VOICE_PREFIXES = [
  "en-IN",
  "en-GB",
  "en-US",
  "en",
  "kn",
  "hi",
  "ta",
  "te",
  "ml",
  "mr",
  "bn",
  "gu",
];

function scoreVoice(voice) {
  const lang = (voice?.lang || "").toLowerCase();
  for (let i = 0; i < PREFERRED_VOICE_PREFIXES.length; i += 1) {
    if (lang.startsWith(PREFERRED_VOICE_PREFIXES[i].toLowerCase())) {
      return i;
    }
  }
  return PREFERRED_VOICE_PREFIXES.length;
}

/**
 * Offline Web Speech API (SpeechSynthesis) narrator for Guided Cooking Mode.
 * Supports English & Indian language voices, speech speed, autoplay-next,
 * strict previous-utterance cancellation, and graceful fallback when unsupported.
 */
export function useVoiceNarrator() {
  const synth =
    typeof window !== "undefined" && "speechSynthesis" in window
      ? window.speechSynthesis
      : null;

  const isSupported = Boolean(synth && typeof SpeechSynthesisUtterance !== "undefined");

  const [voices, setVoices] = useState([]);
  const [selectedVoiceURI, setSelectedVoiceURI] = useState("");
  const [rate, setRate] = useState(1.0);
  const [volume, setVolume] = useState(1.0);
  const [autoPlay, setAutoPlay] = useState(true);
  const [status, setStatus] = useState("idle"); // "idle" | "speaking" | "paused"
  const utteranceRef = useRef(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    if (!isSupported) {
      return () => {
        mountedRef.current = false;
      };
    }

    const loadVoices = () => {
      if (!mountedRef.current) return;
      const raw = synth.getVoices() || [];
      const sorted = [...raw].sort((a, b) => scoreVoice(a) - scoreVoice(b));
      setVoices(sorted);
      if (sorted.length > 0) {
        setSelectedVoiceURI((prev) => {
          if (prev && sorted.some((v) => v.voiceURI === prev)) return prev;
          const preferred =
            sorted.find((v) => v.lang.toLowerCase().startsWith("en-in")) ||
            sorted.find((v) => v.lang.toLowerCase().startsWith("en")) ||
            sorted[0];
          return preferred?.voiceURI || "";
        });
      }
    };

    loadVoices();
    synth.addEventListener?.("voiceschanged", loadVoices);
    return () => {
      mountedRef.current = false;
      utteranceRef.current = null;
      synth.removeEventListener?.("voiceschanged", loadVoices);
      synth.cancel();
    };
  }, [isSupported, synth]);

  const stop = useCallback(() => {
    if (!isSupported) return;
    utteranceRef.current = null;
    synth.cancel();
    if (mountedRef.current) setStatus("idle");
  }, [isSupported, synth]);

  const speak = useCallback(
    (text, onEndCallback = null) => {
      if (!isSupported || !text) return false;
      // Stop previous speech cleanly before starting a new step
      utteranceRef.current = null;
      synth.cancel();

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = rate;
      utterance.volume = volume;
      const chosenVoice = voices.find((v) => v.voiceURI === selectedVoiceURI);
      if (chosenVoice) {
        utterance.voice = chosenVoice;
        utterance.lang = chosenVoice.lang;
      } else {
        utterance.lang = "en-IN";
      }

      utterance.onstart = () => {
        if (mountedRef.current && utteranceRef.current === utterance) {
          setStatus("speaking");
        }
      };
      utterance.onpause = () => {
        if (mountedRef.current && utteranceRef.current === utterance) {
          setStatus("paused");
        }
      };
      utterance.onresume = () => {
        if (mountedRef.current && utteranceRef.current === utterance) {
          setStatus("speaking");
        }
      };
      utterance.onend = () => {
        if (utteranceRef.current === utterance) {
          utteranceRef.current = null;
          if (mountedRef.current) {
            setStatus("idle");
            onEndCallback?.();
          }
        }
      };
      utterance.onerror = () => {
        if (utteranceRef.current === utterance) {
          utteranceRef.current = null;
          if (mountedRef.current) setStatus("idle");
        }
      };

      utteranceRef.current = utterance;
      if (mountedRef.current) setStatus("speaking");
      synth.speak(utterance);
      return true;
    },
    [isSupported, synth, rate, volume, voices, selectedVoiceURI]
  );

  const pause = useCallback(() => {
    if (!isSupported) return;
    if (synth.speaking && !synth.paused) {
      synth.pause();
      if (mountedRef.current) setStatus("paused");
    }
  }, [isSupported, synth]);

  const resume = useCallback(() => {
    if (!isSupported) return;
    if (synth.paused) {
      synth.resume();
      if (mountedRef.current) setStatus("speaking");
    }
  }, [isSupported, synth]);

  return {
    isSupported,
    voices,
    selectedVoiceURI,
    setSelectedVoiceURI,
    rate,
    setRate,
    volume,
    setVolume,
    autoPlay,
    setAutoPlay,
    status,
    speak,
    pause,
    resume,
    stop,
  };
}
