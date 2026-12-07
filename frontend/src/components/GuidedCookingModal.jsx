import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowLeft,
  Volume2,
  VolumeX,
  Play,
  Pause,
  RotateCcw,
  SkipBack,
  SkipForward,
  Square,
  Settings2,
  Timer,
  CheckCircle2,
  Heart,
  Star,
  Home,
  Award,
  AlertCircle,
  AlertTriangle,
  Lightbulb,
  Bot,
  Send,
  X,
  Clock,
} from "lucide-react";
import { api } from "../services/api";
import { cookingTimerStore, useCookingTimer } from "../hooks/useAppHooks";
import { useVoiceNarrator } from "../hooks/useVoiceNarrator";
import { RecipeImage } from "./RecipeImage";

const STEP_HELP_PROMPTS = [
  "Why is my curry too watery?",
  "How do I know when the onions are cooked?",
  "Can I replace this ingredient?",
  "What should I do if the food is burning?",
  "Explain this cooking step in simpler language.",
];

/** Safely render inline **bold** segments without HTML injection. */
function renderFormattedText(text) {
  if (!text) return null;
  const parts = String(text).split(/(\*\*[^*\n]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

/** Extract explicit timer minutes from a step instruction if mentioned. */
function detectStepMinutes(text = "") {
  const match = text.match(/(\d+)\s*(?:to\s*\d+\s*)?(?:min|minute|minutes|mins)\b/i);
  if (!match) return null;
  const mins = Number(match[1]);
  return Number.isFinite(mins) && mins > 0 && mins <= 240 ? mins : null;
}

/** Play a gentle 3-note chime via Web Audio API when the countdown completes. */
function playTimerChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    [523.25, 659.25, 783.99].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.08, ctx.currentTime + idx * 0.14);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.14 + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + idx * 0.14);
      osc.stop(ctx.currentTime + idx * 0.14 + 0.35);
    });
  } catch {
    // Ignore audio context restrictions
  }
}

/**
 * Isolated countdown timer widget: 1s ticks never re-render steps or AI drawer,
 * and switching steps never restarts or resets an active timer.
 */
const StepTimerCard = memo(function StepTimerCard({
  recipeTitle,
  currentStep,
  suggestedMinutes,
  onToast,
}) {
  const timer = useCookingTimer();
  const [stepTimerInput, setStepTimerInput] = useState(String(suggestedMinutes || 5));

  // Only update suggested input when no timer is actively running/paused
  useEffect(() => {
    if (timer.secondsLeft === 0) {
      setStepTimerInput(String(suggestedMinutes || 5));
    }
  }, [currentStep, suggestedMinutes, timer.secondsLeft]);

  const handleStartTimer = () => {
    const mins = Number(stepTimerInput);
    if (!Number.isFinite(mins) || mins <= 0) {
      onToast?.("Enter valid timer minutes", "error");
      return;
    }
    cookingTimerStore.startTimer(mins, `Step ${currentStep + 1} • ${recipeTitle}`, () => {
      playTimerChime();
      onToast?.(`Timer finished for Step ${currentStep + 1}!`, "success", 6500);
    });
    onToast?.(`Started ${mins}m cooking timer`, "success");
  };

  return (
    <section className="cooking-step-timer" aria-label="Step Cooking Timer">
      <div className="timer-head">
        <Timer size={18} className="text-green" />
        <span>Cooking Timer</span>
        {timer.secondsLeft > 0 && (
          <strong className="timer-readout" aria-live="polite">
            {timer.formatted}
          </strong>
        )}
      </div>

      <div className="timer-actions">
        <input
          type="number"
          min="1"
          max="240"
          value={stepTimerInput}
          onChange={(e) => setStepTimerInput(e.target.value)}
          aria-label="Timer minutes"
        />
        <span>min</span>
        <button type="button" className="btn-primary-sm" onClick={handleStartTimer}>
          <Play size={14} />{" "}
          <span>{suggestedMinutes ? `Start ${suggestedMinutes}m` : "Start Timer"}</span>
        </button>

        {timer.secondsLeft > 0 && (
          <>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={cookingTimerStore.togglePause}
            >
              {timer.isRunning ? <Pause size={14} /> : <Play size={14} />}
              <span>{timer.isRunning ? "Pause Timer" : "Resume Timer"}</span>
            </button>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={cookingTimerStore.resetTimer}
            >
              <RotateCcw size={14} /> <span>Reset Timer</span>
            </button>
          </>
        )}
      </div>
    </section>
  );
});

/**
 * Contextual Gemini cooking helper inside Guided Cooking Mode.
 * Uses the existing /api/chat backend without duplicating the main chatbot tab.
 */
const AskAssistantDrawer = memo(function AskAssistantDrawer({
  recipe,
  currentStep,
  totalSteps,
  stepText,
  profile,
  selectedIngredients,
  aiConfigured,
  onClose,
  onToast,
}) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [qaHistory, setQaHistory] = useState([]);
  const abortRef = useRef(null);
  const endRef = useRef(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [qaHistory.length, loading]);

  const askQuestion = useCallback(
    async (rawText) => {
      const q = (rawText || "").trim();
      if (!q || loading) return;

      const historyTurns = qaHistory
        .filter((m) => !m.isError)
        .slice(-6)
        .map((m) => ({ role: m.role, content: m.content }));

      setQaHistory((prev) => [...prev, { id: `u-${Date.now()}`, role: "user", content: q }]);
      setQuestion("");
      setLoading(true);

      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const res = await api.chat(
          {
            message: q,
            history: historyTurns,
            dietary_preference: profile?.dietary_preference || "all",
            allergies: profile?.allergies || [],
            available_ingredients: selectedIngredients || [],
            recipe_context: {
              recipe_title: recipe.title,
              cuisine: recipe.cuisine || "",
              current_step_number: currentStep + 1,
              total_steps: totalSteps,
              current_step_text: stepText,
              ingredients: (recipe.ingredients || []).map(
                (i) => `${i.name}${i.quantity ? ` (${i.quantity})` : ""}`
              ),
            },
          },
          controller.signal
        );
        setQaHistory((prev) => [
          ...prev,
          { id: `a-${Date.now()}`, role: "assistant", content: res.reply },
        ]);
      } catch (err) {
        if (err?.name === "AbortError") return;
        const msg = err.message || "Unable to reach Cooking Assistant right now.";
        setQaHistory((prev) => [
          ...prev,
          { id: `e-${Date.now()}`, role: "assistant", content: msg, isError: true },
        ]);
        onToast?.(msg, "error");
      } finally {
        if (abortRef.current === controller) {
          setLoading(false);
        }
      }
    },
    [loading, qaHistory, profile, selectedIngredients, recipe, currentStep, totalSteps, stepText, onToast]
  );

  return (
    <section className="guided-ai-drawer" aria-label="Ask Cooking Assistant">
      <div className="section-head-row">
        <h3>
          <Bot size={17} className="text-green" /> Ask Cooking Assistant
        </h3>
        <button
          type="button"
          className="icon-btn-top sm"
          onClick={onClose}
          aria-label="Close Ask Cooking Assistant"
        >
          <X size={16} />
        </button>
      </div>
      <p className="muted-text">
        Context: <strong>{recipe.title}</strong> • Step {currentStep + 1} of {totalSteps}
      </p>

      {!aiConfigured && (
        <div className="warning-banner compact">
          <AlertTriangle size={16} />
          <span>Gemini API key not configured on backend.</span>
        </div>
      )}

      <div className="starter-chips">
        {STEP_HELP_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            className="starter-chip"
            disabled={loading}
            onClick={() => askQuestion(prompt)}
          >
            {prompt}
          </button>
        ))}
      </div>

      {qaHistory.length > 0 && (
        <div className="guided-ai-messages">
          {qaHistory.map((item) => (
            <div
              key={item.id}
              className={`chat-bubble ${item.role} ${item.isError ? "chat-error" : ""}`}
            >
              <div className="chat-role">
                {item.role === "assistant" ? "Cooking Assistant" : "You"}
              </div>
              <div className="chat-text">{renderFormattedText(item.content)}</div>
            </div>
          ))}
          {loading && <div className="muted-text">Thinking about your step...</div>}
          <div ref={endRef} />
        </div>
      )}

      <form
        className="chat-input-bar"
        onSubmit={(e) => {
          e.preventDefault();
          askQuestion(question);
        }}
      >
        <input
          type="text"
          value={question}
          maxLength={1500}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about this step, spices, heat, or fixes..."
          aria-label="Ask Cooking Assistant about this step"
        />
        <button
          type="submit"
          className="chat-send-btn"
          disabled={loading || !question.trim()}
          aria-label="Send cooking question"
        >
          <Send size={16} />
        </button>
      </form>
    </section>
  );
});

export const GuidedCookingModal = memo(function GuidedCookingModal({
  recipe,
  profile,
  selectedIngredients = [],
  aiConfigured = false,
  onToggleFavorite,
  onRateRecipe,
  onReturnHome,
  onClose,
  onToast,
}) {
  const steps = useMemo(
    () =>
      recipe?.instructions?.length
        ? recipe.instructions
        : ["Prepare ingredients carefully and serve warm."],
    [recipe]
  );
  const totalSteps = steps.length;

  const [currentStep, setCurrentStep] = useState(0);
  const [completedSteps, setCompletedSteps] = useState([]);
  const [isFinished, setIsFinished] = useState(false);
  const [showVoiceSettings, setShowVoiceSettings] = useState(false);
  const [showAskAI, setShowAskAI] = useState(false);
  const [confirmExit, setConfirmExit] = useState(false);
  const [hoverRating, setHoverRating] = useState(0);

  const narrator = useVoiceNarrator();

  const currentStepText = steps[currentStep] || "";
  const explicitMinutes = detectStepMinutes(currentStepText);
  const estimatedStepMinutes =
    explicitMinutes ||
    Math.max(2, Math.round((Number(recipe?.cook_time_minutes) || 15) / Math.max(totalSteps, 1)));

  // Reset or restore persisted cooking step progress when opening a recipe
  useEffect(() => {
    setCurrentStep(0);
    setCompletedSteps([]);
    setIsFinished(false);
    setConfirmExit(false);
    if (!recipe?.id || recipe?.isAdjusted) return undefined;

    let active = true;
    api.getCookingProgress(recipe.id).then((res) => {
      if (!active || !res?.progress) return;
      const savedStep = Number(res.progress.current_step) || 0;
      if (!res.progress.is_completed && savedStep > 0 && savedStep < totalSteps) {
        setCurrentStep(savedStep);
        setCompletedSteps(
          Array.isArray(res.progress.completed_steps) ? res.progress.completed_steps : []
        );
      }
    });
    return () => {
      active = false;
    };
  }, [recipe?.id, recipe?.title, recipe?.isAdjusted, totalSteps]);

  // Stop speech cleanly on unmount
  useEffect(() => {
    return () => {
      narrator.stop();
    };
  }, [narrator.stop]);

  // Prevent accidental browser tab close/refresh during active cooking session
  useEffect(() => {
    if (isFinished) return undefined;
    const handleBeforeUnload = (e) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [isFinished]);

  const requestExit = useCallback(() => {
    if (isFinished) {
      narrator.stop();
      onClose();
      return;
    }
    setConfirmExit(true);
  }, [isFinished, narrator, onClose]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === "Escape") {
        requestExit();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [requestExit]);

  const speakStep = useCallback(
    (stepIdx) => {
      const text = `Step ${stepIdx + 1} of ${totalSteps}. ${steps[stepIdx]}`;
      narrator.speak(text);
    },
    [steps, totalSteps, narrator]
  );

  const handlePlay = () => {
    if (!narrator.isSupported) {
      onToast?.("Text-to-Speech is unavailable in this browser; follow the step card below.", "info");
      return;
    }
    if (narrator.status === "paused") {
      narrator.resume();
    } else {
      speakStep(currentStep);
    }
  };

  const handleRepeat = () => {
    if (!narrator.isSupported) {
      onToast?.("Text-to-Speech is unavailable in this browser.", "info");
      return;
    }
    speakStep(currentStep);
  };

  const handleNextStep = () => {
    narrator.stop();
    const updatedCompleted = Array.from(new Set([...completedSteps, currentStep]));
    setCompletedSteps(updatedCompleted);
    if (currentStep >= totalSteps - 1) {
      setIsFinished(true);
      if (recipe?.id && !recipe?.isAdjusted) {
        api.completeCookingProgress(recipe.id);
      }
      onToast?.("All steps completed! Great cooking!", "success");
      return;
    }
    const next = currentStep + 1;
    setCurrentStep(next);
    if (recipe?.id && !recipe?.isAdjusted) {
      api.saveCookingProgress(recipe.id, {
        current_step: next,
        completed_steps: updatedCompleted,
        is_completed: false,
      });
    }
    if (narrator.autoPlay && narrator.isSupported) {
      speakStep(next);
    }
  };

  const handlePrevStep = () => {
    if (currentStep <= 0) return;
    narrator.stop();
    const prev = currentStep - 1;
    setCurrentStep(prev);
    if (recipe?.id && !recipe?.isAdjusted) {
      api.saveCookingProgress(recipe.id, {
        current_step: prev,
        completed_steps: completedSteps,
        is_completed: false,
      });
    }
    if (narrator.autoPlay && narrator.isSupported) {
      speakStep(prev);
    }
  };

  if (!recipe) return null;

  const progressPct = isFinished
    ? 100
    : Math.round(((currentStep + 1) / totalSteps) * 100);

  return (
    <div
      className="cooking-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={`Guided Cooking Mode for ${recipe.title}`}
    >
      <header className="cooking-topbar">
        <button
          type="button"
          className="hero-icon-btn-inline"
          onClick={requestExit}
          aria-label="Exit Guided Cooking Mode"
        >
          <ArrowLeft size={20} />
        </button>

        <div className="cooking-topbar-title">
          <span className="cooking-kicker">Guided Cooking Mode</span>
          <strong>{recipe.title}</strong>
        </div>

        <div className="cooking-topbar-right">
          <button
            type="button"
            className={`hero-icon-btn-inline ${showAskAI ? "active" : ""}`}
            onClick={() => setShowAskAI((v) => !v)}
            aria-label="Ask Cooking Assistant"
            title="Ask Cooking Assistant (Gemini AI)"
          >
            <Bot size={19} />
          </button>
          <button
            type="button"
            className={`hero-icon-btn-inline ${showVoiceSettings ? "active" : ""}`}
            onClick={() => setShowVoiceSettings((v) => !v)}
            aria-label="Voice settings"
            title="Voice & Speech Settings"
          >
            <Settings2 size={19} />
          </button>
        </div>
      </header>

      {confirmExit && (
        <div className="exit-confirm-banner" role="alertdialog" aria-label="Confirm Exit Cooking">
          <div>
            <strong>Leave Guided Cooking Mode?</strong>
            <p className="muted-text">
              Preventing accidental exit — tap Keep Cooking to stay on Step {currentStep + 1}.
            </p>
          </div>
          <div className="exit-confirm-actions">
            <button
              type="button"
              className="btn-primary-sm"
              onClick={() => setConfirmExit(false)}
            >
              Keep Cooking
            </button>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={() => {
                narrator.stop();
                onClose();
              }}
            >
              Exit Session
            </button>
          </div>
        </div>
      )}

      <div className="cooking-body">
        {/* Hero strip with Recipe photo & step progress */}
        <div className="cooking-hero-strip">
          <RecipeImage
            src={recipe.image_url}
            alt={recipe.title}
            cuisine={recipe.cuisine}
            className="cooking-thumb-frame"
            eager
          />
          <div className="cooking-progress-meta">
            <div className="cooking-step-counter">
              <span>
                {isFinished
                  ? `Completed all ${totalSteps} steps`
                  : `Step ${currentStep + 1} of ${totalSteps}`}
              </span>
              <strong>{progressPct}%</strong>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${progressPct}%` }} />
            </div>
            <div className="step-dots-row">
              {steps.map((_, idx) => (
                <button
                  key={idx}
                  type="button"
                  className={`step-dot ${
                    idx === currentStep && !isFinished ? "current" : ""
                  } ${completedSteps.includes(idx) || isFinished ? "done" : ""}`}
                  onClick={() => {
                    narrator.stop();
                    setIsFinished(false);
                    setCurrentStep(idx);
                    if (recipe?.id && !recipe?.isAdjusted) {
                      api.saveCookingProgress(recipe.id, {
                        current_step: idx,
                        completed_steps: completedSteps,
                        is_completed: false,
                      });
                    }
                    if (narrator.autoPlay && narrator.isSupported) speakStep(idx);
                  }}
                  aria-label={`Go to step ${idx + 1}`}
                >
                  {idx + 1}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Voice Settings Drawer */}
        {showVoiceSettings && (
          <section className="voice-settings-card" aria-label="Voice Settings">
            <div className="section-head-row">
              <h3>Voice Narration Settings</h3>
              <label className="toggle-switch">
                <input
                  type="checkbox"
                  checked={narrator.autoPlay}
                  onChange={(e) => narrator.setAutoPlay(e.target.checked)}
                />
                <span>Autoplay next step</span>
              </label>
            </div>

            {!narrator.isSupported ? (
              <p className="muted-text">
                Device Text-to-Speech is unavailable in this browser. Visual step instructions remain
                active below.
              </p>
            ) : (
              <div className="voice-sliders">
                <label>
                  <span>Speech Speed: {narrator.rate.toFixed(1)}x</span>
                  <input
                    type="range"
                    min="0.7"
                    max="1.5"
                    step="0.1"
                    value={narrator.rate}
                    onChange={(e) => narrator.setRate(Number(e.target.value))}
                  />
                </label>
                <label>
                  <span>Voice Volume: {Math.round(narrator.volume * 100)}%</span>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.1"
                    value={narrator.volume}
                    onChange={(e) => narrator.setVolume(Number(e.target.value))}
                  />
                </label>
                {narrator.voices.length > 0 && (
                  <label>
                    <span>Device Voice (English &amp; Indian Languages)</span>
                    <select
                      value={narrator.selectedVoiceURI}
                      onChange={(e) => narrator.setSelectedVoiceURI(e.target.value)}
                    >
                      {narrator.voices.map((v) => (
                        <option key={v.voiceURI} value={v.voiceURI}>
                          {v.name} ({v.lang})
                        </option>
                      ))}
                    </select>
                  </label>
                )}
              </div>
            )}
          </section>
        )}

        {/* Optional Gemini AI Step Help Drawer */}
        {showAskAI && !isFinished && (
          <AskAssistantDrawer
            recipe={recipe}
            currentStep={currentStep}
            totalSteps={totalSteps}
            stepText={currentStepText}
            profile={profile}
            selectedIngredients={selectedIngredients}
            aiConfigured={aiConfigured}
            onClose={() => setShowAskAI(false)}
            onToast={onToast}
          />
        )}

        {isFinished ? (
          /* Cooking Completion Screen */
          <section className="completion-card">
            <div className="completion-badge">
              <Award size={34} />
            </div>
            <RecipeImage
              src={recipe.image_url}
              alt={recipe.title}
              cuisine={recipe.cuisine}
              className="completion-recipe-img"
              eager
            />
            <h1>Dish Complete!</h1>
            <p className="muted-text">
              You finished cooking <strong>{recipe.title}</strong>. Serve warm and enjoy!
            </p>

            <div className="completion-actions-grid">
              {recipe.id && (
                <button
                  type="button"
                  className="btn-secondary-lg"
                  onClick={() => onToggleFavorite(recipe)}
                >
                  <Heart size={18} fill={recipe.is_favorite ? "#ef4444" : "none"} />
                  <span>{recipe.is_favorite ? "Saved in Favorites" : "Save to Favorites"}</span>
                </button>
              )}

              <button
                type="button"
                className="btn-primary"
                onClick={() => {
                  narrator.stop();
                  onReturnHome();
                }}
              >
                <Home size={18} />
                <span>Return to Home</span>
              </button>
            </div>

            {recipe.id && (
              <div className="completion-rating">
                <h3>Rate This Recipe</h3>
                <div className="stars-row">
                  {[1, 2, 3, 4, 5].map((star) => {
                    const active = (hoverRating || recipe.user_rating || 0) >= star;
                    return (
                      <button
                        key={star}
                        type="button"
                        className={`star-btn ${active ? "active" : ""}`}
                        onMouseEnter={() => setHoverRating(star)}
                        onMouseLeave={() => setHoverRating(0)}
                        onClick={() => onRateRecipe(recipe.id, star)}
                        aria-label={`Rate ${star} stars`}
                      >
                        <Star size={28} fill={active ? "currentColor" : "none"} />
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </section>
        ) : (
          <>
            {/* Large Readable Step Card */}
            <section className="step-focus-card" key={`step-${currentStep}`}>
              <div className="step-focus-header">
                <div className="step-header-pills">
                  <span className="step-pill-large">
                    STEP {currentStep + 1} OF {totalSteps}
                  </span>
                  <span className="step-time-pill">
                    <Clock size={13} />
                    {explicitMinutes
                      ? `${explicitMinutes} min`
                      : `~${estimatedStepMinutes} min est.`}
                  </span>
                </div>

                <span className={`voice-state-pill ${narrator.status}`}>
                  {narrator.isSupported ? (
                    narrator.status === "speaking" ? (
                      <>
                        <Volume2 size={14} /> Speaking
                      </>
                    ) : narrator.status === "paused" ? (
                      <>
                        <Pause size={14} /> Paused
                      </>
                    ) : (
                      <>
                        <VolumeX size={14} /> Voice Ready
                      </>
                    )
                  ) : (
                    <>
                      <AlertCircle size={14} /> Text Mode
                    </>
                  )}
                </span>
              </div>

              <p className="step-instruction-large">{currentStepText}</p>
            </section>

            {/* Cooking Tips */}
            {recipe.cooking_tips?.length > 0 && (
              <section className="tips-box compact">
                <h4>
                  <Lightbulb size={15} /> Cooking Tips
                </h4>
                <ul>
                  {recipe.cooking_tips.slice(0, 2).map((tip, idx) => (
                    <li key={idx}>{tip}</li>
                  ))}
                </ul>
              </section>
            )}

            {/* Persistent Countdown Timer */}
            <StepTimerCard
              recipeTitle={recipe.title}
              currentStep={currentStep}
              suggestedMinutes={estimatedStepMinutes}
              onToast={onToast}
            />

            {/* Large Touch-Friendly Controls */}
            <section className="voice-controls-deck">
              <div className="voice-deck-row">
                <button
                  type="button"
                  className="voice-ctrl-btn primary"
                  onClick={handlePlay}
                  disabled={!narrator.isSupported}
                >
                  <Play size={18} />
                  <span>Play Voice</span>
                </button>

                <button
                  type="button"
                  className="voice-ctrl-btn"
                  onClick={narrator.pause}
                  disabled={!narrator.isSupported || narrator.status !== "speaking"}
                >
                  <Pause size={18} />
                  <span>Pause Voice</span>
                </button>

                <button
                  type="button"
                  className="voice-ctrl-btn"
                  onClick={narrator.resume}
                  disabled={!narrator.isSupported || narrator.status !== "paused"}
                >
                  <Volume2 size={18} />
                  <span>Resume Voice</span>
                </button>

                <button
                  type="button"
                  className="voice-ctrl-btn"
                  onClick={handleRepeat}
                  disabled={!narrator.isSupported}
                >
                  <RotateCcw size={18} />
                  <span>Repeat Step</span>
                </button>

                <button
                  type="button"
                  className="voice-ctrl-btn danger"
                  onClick={narrator.stop}
                  disabled={!narrator.isSupported || narrator.status === "idle"}
                >
                  <Square size={17} />
                  <span>Stop Voice</span>
                </button>
              </div>

              <div className="step-nav-row">
                <button
                  type="button"
                  className="step-nav-btn"
                  onClick={handlePrevStep}
                  disabled={currentStep === 0}
                >
                  <SkipBack size={20} />
                  <span>Previous Step</span>
                </button>

                <button type="button" className="step-nav-btn next" onClick={handleNextStep}>
                  {currentStep >= totalSteps - 1 ? (
                    <>
                      <CheckCircle2 size={20} />
                      <span>Finish Cooking</span>
                    </>
                  ) : (
                    <>
                      <span>Next Step</span>
                      <SkipForward size={20} />
                    </>
                  )}
                </button>
              </div>

              <button
                type="button"
                className="ask-assistant-bar-btn"
                onClick={() => setShowAskAI((v) => !v)}
              >
                <Bot size={17} />
                <span>
                  {showAskAI
                    ? "Hide Cooking Assistant Help"
                    : "Ask Cooking Assistant (Step Help & Substitutions)"}
                </span>
              </button>
            </section>
          </>
        )}
      </div>
    </div>
  );
});

export default GuidedCookingModal;
