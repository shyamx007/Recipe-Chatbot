import React, { memo, useCallback, useEffect, useRef, useState } from "react";
import { User, Moon, Sun, ShieldCheck, Server, Check, Plus, X } from "lucide-react";
import { getApiBaseUrl, setCustomApiBaseUrl } from "../services/api";

const DIETS = [
  { id: "all", label: "All Recipes" },
  { id: "vegetarian", label: "Vegetarian" },
  { id: "vegan", label: "Vegan" },
  { id: "egg", label: "Eggetarian" },
  { id: "non-vegetarian", label: "Non-Vegetarian" },
  { id: "gluten-free", label: "Gluten-Free" },
];

const ALL_CUISINES = [
  "South Indian",
  "North Indian",
  "Chinese",
  "Italian",
  "Continental",
  "Mexican",
];

const COMMON_ALLERGIES = ["dairy", "nuts", "gluten", "egg", "fish", "soy"];

export const PreferencesModal = memo(function PreferencesModal({
  open,
  profile,
  health,
  onClose,
  onSaveProfile,
  onReconnectBackend,
  onToast,
}) {
  const [closing, setClosing] = useState(false);
  const [name, setName] = useState(profile?.name || "Home Chef");
  const [diet, setDiet] = useState(profile?.dietary_preference || "all");
  const [allergies, setAllergies] = useState(profile?.allergies || []);
  const [cuisines, setCuisines] = useState(profile?.preferred_cuisines || []);
  const [darkMode, setDarkMode] = useState(Boolean(profile?.dark_mode));
  const [customAllergy, setCustomAllergy] = useState("");
  const [serverUrl, setServerUrl] = useState(getApiBaseUrl());
  const closeTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (closeTimerRef.current) clearTimeout(closeTimerRef.current);
    };
  }, []);

  useEffect(() => {
    if (open) {
      if (closeTimerRef.current) {
        clearTimeout(closeTimerRef.current);
        closeTimerRef.current = null;
      }
      setClosing(false);
      setName(profile?.name || "Home Chef");
      setDiet(profile?.dietary_preference || "all");
      setAllergies(profile?.allergies || []);
      setCuisines(profile?.preferred_cuisines || []);
      setDarkMode(Boolean(profile?.dark_mode));
      setServerUrl(getApiBaseUrl());
    }
  }, [open, profile]);

  const requestClose = useCallback(() => {
    setClosing(true);
    if (closeTimerRef.current) clearTimeout(closeTimerRef.current);
    closeTimerRef.current = setTimeout(() => {
      closeTimerRef.current = null;
      setClosing(false);
      onClose();
    }, 220);
  }, [onClose]);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape") requestClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, requestClose]);

  if (!open && !closing) return null;

  const toggleAllergy = (a) => {
    setAllergies((prev) =>
      prev.includes(a) ? prev.filter((item) => item !== a) : [...prev, a]
    );
  };

  const toggleCuisine = (c) => {
    setCuisines((prev) =>
      prev.includes(c) ? prev.filter((item) => item !== c) : [...prev, c]
    );
  };

  const addCustomAllergy = (e) => {
    e.preventDefault();
    const clean = customAllergy.trim().toLowerCase();
    if (!clean) return;
    if (!allergies.includes(clean)) {
      setAllergies((prev) => [...prev, clean]);
    }
    setCustomAllergy("");
  };

  const handleSave = async () => {
    await onSaveProfile({
      name: name.trim() || "Home Chef",
      dietary_preference: diet,
      allergies,
      preferred_cuisines: cuisines,
      dark_mode: darkMode,
    });
    requestClose();
  };

  const handleApplyServerUrl = async (e) => {
    e.preventDefault();
    const clean = (serverUrl || "").trim();
    if (clean && clean !== "/api" && !/^https?:\/\/[^/\s]+/i.test(clean)) {
      onToast?.("Enter a valid URL starting with https:// or http:// (or leave blank for /api).", "error");
      return;
    }
    setCustomApiBaseUrl(clean);
    onToast?.("Backend API URL updated. Checking connection...", "info");
    await onReconnectBackend();
  };

  return (
    <div
      className={`modal-backdrop ${closing ? "is-closing" : ""}`}
      onClick={requestClose}
      role="dialog"
      aria-modal="true"
      aria-label="Kitchen Preferences"
    >
      <div
        className={`detail-sheet prefs-sheet ${closing ? "is-closing" : ""}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="prefs-sheet-header">
          <div className="prefs-title-group">
            <div className="avatar-circle sm">
              <User size={20} />
            </div>
            <div>
              <h2>Kitchen Preferences</h2>
              <p className="muted-text">Diet, allergies, theme &amp; server connection</p>
            </div>
          </div>
          <button
            type="button"
            className="icon-btn-top"
            onClick={requestClose}
            aria-label="Close preferences"
          >
            <X size={18} />
          </button>
        </div>

        <div className="detail-content">
          <div className="prefs-theme-row">
            <span>Appearance</span>
            <button
              type="button"
              className="theme-toggle-btn"
              onClick={() => {
                const next = !darkMode;
                setDarkMode(next);
                onSaveProfile({ dark_mode: next });
              }}
              aria-label="Toggle dark mode"
            >
              {darkMode ? <Sun size={16} /> : <Moon size={16} />}
              <span>{darkMode ? "Light Mode" : "Dark Mode"}</span>
            </button>
          </div>

          <div className="filter-group">
            <label>Display Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Your name"
            />
          </div>

          <div className="filter-group">
            <label>Default Dietary Preference</label>
            <div className="pill-scroll">
              {DIETS.map((d) => (
                <button
                  key={d.id}
                  type="button"
                  className={`filter-pill ${diet === d.id ? "active" : ""}`}
                  onClick={() => setDiet(d.id)}
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          <div className="filter-group">
            <label>
              <ShieldCheck size={14} /> Allergies &amp; Exclusions
            </label>
            <div className="chip-grid">
              {Array.from(new Set([...COMMON_ALLERGIES, ...allergies])).map((a) => {
                const active = allergies.includes(a);
                return (
                  <button
                    key={a}
                    type="button"
                    className={`ing-chip ${active ? "selected" : ""}`}
                    onClick={() => toggleAllergy(a)}
                  >
                    <span>{a}</span>
                    {active ? <X size={13} /> : <Plus size={13} />}
                  </button>
                );
              })}
            </div>
            <form className="custom-ing-form" onSubmit={addCustomAllergy}>
              <input
                type="text"
                value={customAllergy}
                onChange={(e) => setCustomAllergy(e.target.value)}
                placeholder="Add custom allergy (e.g., mushroom)"
              />
              <button type="submit" className="btn-secondary-sm">
                Add
              </button>
            </form>
          </div>

          <div className="filter-group">
            <label>Favorite Cuisines</label>
            <div className="chip-grid">
              {ALL_CUISINES.map((c) => {
                const active = cuisines.includes(c);
                return (
                  <button
                    key={c}
                    type="button"
                    className={`ing-chip ${active ? "active" : ""}`}
                    onClick={() => toggleCuisine(c)}
                  >
                    <span>{c}</span>
                    {active && <Check size={13} />}
                  </button>
                );
              })}
            </div>
          </div>

          <button type="button" className="btn-primary full" onClick={handleSave}>
            Save Preferences
          </button>

          <div className="prefs-divider" />

          <h3 className="prefs-subhead">
            <Server size={16} /> Backend &amp; Gemini Status
          </h3>
          <div className="status-grid">
            <div className="status-row">
              <span>Database</span>
              <strong className={health ? "text-green" : "text-amber"}>
                {health ? `Connected (${health.recipes_count} recipes)` : "Offline Cache"}
              </strong>
            </div>
            <div className="status-row">
              <span>Gemini Chatbot</span>
              <strong className={health?.ai_configured ? "text-green" : "text-amber"}>
                {health?.ai_configured ? `Ready (${health.ai_model})` : "API Key Not Set"}
              </strong>
            </div>
          </div>

          <form className="filter-group" onSubmit={handleApplyServerUrl}>
            <label>Backend API Endpoint URL (Mobile / Production)</label>
            <div className="custom-ing-form">
              <input
                type="text"
                value={serverUrl}
                onChange={(e) => setServerUrl(e.target.value)}
                placeholder="https://your-backend.example.com/api"
              />
              <button type="submit" className="btn-secondary-sm">
                Connect
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
});

export default PreferencesModal;
