import React, { memo, useCallback, useMemo, useState } from "react";
import { Mic, MicOff, Plus, Search, X, Check } from "lucide-react";
import { useVoiceIngredients } from "../hooks/useAppHooks";

export const IngredientPicker = memo(function IngredientPicker({
  allIngredients,
  selectedIngredients,
  onAddIngredient,
  onRemoveIngredient,
  onClearAll,
  onToast,
  compact = false,
}) {
  const [search, setSearch] = useState("");
  const [customInput, setCustomInput] = useState("");

  const handleVoiceResult = useCallback(
    (transcript) => {
      const tokens = transcript
        .split(/,|and|\s+/)
        .map((t) => t.trim())
        .filter((t) => t.length > 1);
      if (tokens.length) {
        tokens.forEach((t) => onAddIngredient(t));
        onToast?.(`Voice added: ${tokens.join(", ")}`, "success");
      }
    },
    [onAddIngredient, onToast]
  );

  const { isSupported, listening, startListening } = useVoiceIngredients(handleVoiceResult);

  const selectedLower = useMemo(
    () => new Set(selectedIngredients.map((i) => i.toLowerCase())),
    [selectedIngredients]
  );

  const filteredIngredients = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = q
      ? allIngredients.filter(
          (i) =>
            i.name.toLowerCase().includes(q) ||
            i.normalized_name.toLowerCase().includes(q) ||
            i.category.toLowerCase().includes(q)
        )
      : allIngredients;
    return compact ? list.filter((i) => i.is_common_indian || q).slice(0, 18) : list;
  }, [allIngredients, search, compact]);

  const handleAddCustom = useCallback(
    (e) => {
      e.preventDefault();
      const parts = customInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      if (!parts.length) return;
      parts.forEach((part) => onAddIngredient(part));
      setCustomInput("");
    },
    [customInput, onAddIngredient]
  );

  return (
    <div className="ingredient-picker">
      <div className="picker-controls">
        <div className="input-icon-wrap">
          <Search size={16} className="input-icon" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search ingredients (e.g., Paneer, Rice, Tomato)..."
            aria-label="Search ingredients"
          />
          {search && (
            <button
              type="button"
              className="clear-input-btn"
              onClick={() => setSearch("")}
              aria-label="Clear ingredient search"
            >
              <X size={15} />
            </button>
          )}
        </div>

        {isSupported && (
          <button
            type="button"
            className={`voice-btn ${listening ? "listening" : ""}`}
            onClick={() => {
              const ok = startListening();
              if (!ok) onToast?.("Voice input not supported in this browser", "error");
            }}
            title="Speak ingredients"
            aria-label="Voice ingredient input"
          >
            {listening ? <MicOff size={18} /> : <Mic size={18} />}
          </button>
        )}
      </div>

      {!compact && (
        <form className="custom-ing-form" onSubmit={handleAddCustom}>
          <input
            type="text"
            value={customInput}
            onChange={(e) => setCustomInput(e.target.value)}
            placeholder="Add custom ingredient (comma-separated allowed)..."
            aria-label="Add custom ingredient"
          />
          <button type="submit" className="btn-secondary-sm">
            <Plus size={16} /> Add
          </button>
        </form>
      )}

      {selectedIngredients.length > 0 && (
        <div className="selected-tray">
          <div className="selected-tray-header">
            <span>
              <Check size={14} /> Selected Pantry ({selectedIngredients.length})
            </span>
            <button type="button" className="link-btn" onClick={onClearAll}>
              Clear all
            </button>
          </div>
          <div className="chip-grid">
            {selectedIngredients.map((ing) => (
              <button
                key={ing}
                type="button"
                className="ing-chip selected chip-enter"
                onClick={() => onRemoveIngredient(ing)}
              >
                <span>{ing}</span>
                <X size={13} />
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="chip-section-label">
        {compact ? "Quick Indian & Everyday Staples" : "Tap Ingredients You Have"}
      </div>
      <div className="chip-grid">
        {filteredIngredients.map((item) => {
          const isSelected =
            selectedLower.has(item.name.toLowerCase()) ||
            selectedLower.has(item.normalized_name.toLowerCase());
          return (
            <button
              key={item.id}
              type="button"
              className={`ing-chip ${isSelected ? "active" : ""}`}
              onClick={() =>
                isSelected ? onRemoveIngredient(item.name) : onAddIngredient(item.name)
              }
            >
              <span>{item.name}</span>
              {isSelected ? <X size={13} /> : <Plus size={13} />}
            </button>
          );
        })}
        {!filteredIngredients.length && (
          <p className="muted-text">
            No preset ingredient matches &ldquo;{search}&rdquo;. Use the Add box above to add it!
          </p>
        )}
      </div>
    </div>
  );
});
