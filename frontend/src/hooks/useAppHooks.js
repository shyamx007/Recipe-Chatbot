import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { Capacitor } from "@capacitor/core";
import { App as CapApp } from "@capacitor/app";
import { StatusBar, Style } from "@capacitor/status-bar";

/**
 * Toast notification manager with automatic timer cleanup on dismiss/unmount.
 */
export function useToasts() {
  const [toasts, setToasts] = useState([]);
  const timersRef = useRef(new Map());

  const dismissToast = useCallback((id) => {
    const t = timersRef.current.get(id);
    if (t) {
      clearTimeout(t);
      timersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const showToast = useCallback(
    (message, type = "info", durationMs = 3400) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, message, type }]);
      const timerId = setTimeout(() => {
        timersRef.current.delete(id);
        setToasts((prev) => prev.filter((item) => item.id !== id));
      }, durationMs);
      timersRef.current.set(id, timerId);
    },
    []
  );

  useEffect(() => {
    const timers = timersRef.current;
    return () => {
      timers.forEach((timerId) => clearTimeout(timerId));
      timers.clear();
    };
  }, []);

  return { toasts, showToast, dismissToast };
}

/**
 * External store for the cooking countdown timer so 1-second ticks only
 * re-render components subscribed to the countdown readout, never the whole App.
 */
function createCookingTimerStore() {
  let state = {
    secondsLeft: 0,
    isRunning: false,
    label: "",
    formatted: "00:00",
  };
  let intervalId = null;
  let onDoneCallback = null;
  const listeners = new Set();

  const formatSecs = (total) => {
    const mins = Math.floor(total / 60);
    const secs = total % 60;
    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  };

  const emit = () => {
    listeners.forEach((l) => l());
  };

  const stopInterval = () => {
    if (intervalId !== null) {
      clearInterval(intervalId);
      intervalId = null;
    }
  };

  const startInterval = () => {
    stopInterval();
    intervalId = setInterval(() => {
      if (state.secondsLeft <= 1) {
        stopInterval();
        const done = onDoneCallback;
        onDoneCallback = null;
        state = {
          secondsLeft: 0,
          isRunning: false,
          label: state.label,
          formatted: "00:00",
        };
        emit();
        if (done) done();
        return;
      }
      const next = state.secondsLeft - 1;
      state = {
        ...state,
        secondsLeft: next,
        formatted: formatSecs(next),
      };
      emit();
    }, 1000);
  };

  return {
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    getSnapshot() {
      return state;
    },
    startTimer(minutes, timerLabel = "Cooking Timer", onDone = null) {
      const secs = Math.max(1, Math.round(Number(minutes) * 60));
      onDoneCallback = onDone;
      state = {
        secondsLeft: secs,
        isRunning: true,
        label: timerLabel,
        formatted: formatSecs(secs),
      };
      emit();
      startInterval();
    },
    togglePause() {
      if (state.secondsLeft <= 0) return;
      const nextRunning = !state.isRunning;
      state = { ...state, isRunning: nextRunning };
      if (nextRunning) startInterval();
      else stopInterval();
      emit();
    },
    resetTimer() {
      stopInterval();
      onDoneCallback = null;
      state = {
        secondsLeft: 0,
        isRunning: false,
        label: "",
        formatted: "00:00",
      };
      emit();
    },
  };
}

export const cookingTimerStore = createCookingTimerStore();

export function useCookingTimer() {
  return useSyncExternalStore(
    cookingTimerStore.subscribe,
    cookingTimerStore.getSnapshot,
    cookingTimerStore.getSnapshot
  );
}

/**
 * Native Capacitor integration for Android StatusBar and hardware back button.
 */
export function useCapacitorNavigation({ darkMode, onBack }) {
  useEffect(() => {
    if (!Capacitor.isNativePlatform()) return;
    StatusBar.setBackgroundColor({ color: darkMode ? "#0b1410" : "#16a34a" }).catch(() => {});
    StatusBar.setStyle({ style: Style.Dark }).catch(() => {});
  }, [darkMode]);

  useEffect(() => {
    if (!Capacitor.isNativePlatform()) return undefined;
    let listenerHandle = null;
    let active = true;
    CapApp.addListener("backButton", ({ canGoBack }) => {
      const handled = onBack?.();
      if (!handled && !canGoBack) {
        CapApp.exitApp();
      }
    }).then((handle) => {
      if (active) listenerHandle = handle;
      else handle.remove();
    });

    return () => {
      active = false;
      if (listenerHandle) listenerHandle.remove();
    };
  }, [onBack]);
}

/**
 * Web Speech API voice input hook for hands-free ingredient entry with proper cleanup.
 */
export function useVoiceIngredients(onTranscript) {
  const [listening, setListening] = useState(false);
  const recognitionRef = useRef(null);
  const onTranscriptRef = useRef(onTranscript);
  onTranscriptRef.current = onTranscript;

  const SpeechRecognition =
    typeof window !== "undefined"
      ? window.SpeechRecognition || window.webkitSpeechRecognition
      : null;

  const isSupported = Boolean(SpeechRecognition);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // Ignore cleanup errors
        }
        recognitionRef.current = null;
      }
    };
  }, []);

  const startListening = useCallback(() => {
    if (!SpeechRecognition) return false;
    if (recognitionRef.current) {
      try {
        recognitionRef.current.abort();
      } catch {
        // Ignore
      }
    }
    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    recognitionRef.current = recognition;

    setListening(true);
    recognition.onresult = (event) => {
      const text = event.results?.[0]?.[0]?.transcript || "";
      if (text) onTranscriptRef.current?.(text);
    };
    recognition.onerror = () => setListening(false);
    recognition.onend = () => {
      setListening(false);
      if (recognitionRef.current === recognition) {
        recognitionRef.current = null;
      }
    };
    recognition.start();
    return true;
  }, [SpeechRecognition]);

  return { isSupported, listening, startListening };
}
