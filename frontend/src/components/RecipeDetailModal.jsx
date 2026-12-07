import React, { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  X,
  Heart,
  Clock,
  Users,
  ChefHat,
  CheckCircle2,
  AlertCircle,
  ShoppingCart,
  Star,
  Timer,
  Play,
  Pause,
  RotateCcw,
  Lightbulb,
  Check,
  Carrot,
  Milk,
  Flame,
  Wheat,
  Egg,
  Fish,
  Leaf,
  Package,
  AlertTriangle,
  ArrowRight,
  SkipForward,
  SlidersHorizontal,
} from "lucide-react";
import { api } from "../services/api";
import { cookingTimerStore, useCookingTimer } from "../hooks/useAppHooks";
import { RecipeImage } from "./RecipeImage";

function getIngredientIcon(category = "", name = "") {
  const cat = category.toLowerCase();
  const n = name.toLowerCase();
  if (n.includes("egg")) return Egg;
  if (n.includes("fish")) return Fish;
  if (cat.includes("dairy") || n.includes("milk") || n.includes("paneer") || n.includes("curd"))
    return Milk;
  if (cat.includes("spice") || n.includes("chilli") || n.includes("masala")) return Flame;
  if (cat.includes("grain") || n.includes("rice") || n.includes("wheat") || n.includes("flour"))
    return Wheat;
  if (cat.includes("vegetable")) return Carrot;
  if (n.includes("leaves") || n.includes("spinach") || cat.includes("produce")) return Leaf;
  return Package;
}

/**
 * Isolated timer readout box so 1s timer ticks don't re-render the modal or ingredient cards.
 */
const DetailTimerCard = memo(function DetailTimerCard({ recipeTitle, defaultMinutes, onToast }) {
  const timer = useCookingTimer();
  const [customMinutes, setCustomMinutes] = useState(String(defaultMinutes || 15));

  useEffect(() => {
    setCustomMinutes(String(defaultMinutes || 15));
  }, [defaultMinutes, recipeTitle]);

  const handleStartTimer = () => {
    const mins = Number(customMinutes);
    if (!Number.isFinite(mins) || mins <= 0) {
      onToast?.("Enter valid timer minutes", "error");
      return;
    }
    cookingTimerStore.startTimer(mins, recipeTitle, () => {
      onToast?.(`Timer complete for ${recipeTitle}!`, "success", 6000);
    });
    onToast?.(`Started ${mins}-minute cooking timer`, "success");
  };

  return (
    <div className="timer-card">
      <div className="timer-head">
        <Timer size={18} className="text-green" />
        <span>Cooking Timer</span>
        {timer.secondsLeft > 0 && <strong className="timer-readout">{timer.formatted}</strong>}
      </div>
      <div className="timer-actions">
        <input
          type="number"
          min="1"
          max="240"
          value={customMinutes}
          onChange={(e) => setCustomMinutes(e.target.value)}
          aria-label="Timer minutes"
        />
        <span>min</span>
        <button type="button" className="btn-primary-sm" onClick={handleStartTimer}>
          <Play size={14} /> Start
        </button>
        {timer.secondsLeft > 0 && (
          <>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={cookingTimerStore.togglePause}
              aria-label={timer.isRunning ? "Pause timer" : "Resume timer"}
            >
              {timer.isRunning ? <Pause size={14} /> : <Play size={14} />}
            </button>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={cookingTimerStore.resetTimer}
              aria-label="Reset timer"
            >
              <RotateCcw size={14} />
            </button>
          </>
        )}
      </div>
    </div>
  );
});

export const RecipeDetailModal = memo(function RecipeDetailModal({
  recipe,
  selectedIngredients = [],
  onClose,
  onToggleFavorite,
  onAddMissingAndGoToShopping,
  onStartCooking,
  onRateRecipe,
  onToast,
}) {
  const [closing, setClosing] = useState(false);
  const [checkedSteps, setCheckedSteps] = useState({});
  const [hoverRating, setHoverRating] = useState(0);

  // Smart Ingredient Shopping Assistant state
  const [comparison, setComparison] = useState(null);
  const [selectedMissingMap, setSelectedMissingMap] = useState({});
  const [addingToList, setAddingToList] = useState(false);

  // Skip & Adapt ("Your Adjusted Recipe") state
  const [adapting, setAdapting] = useState(false);
  const [adjustedRecipe, setAdjustedRecipe] = useState(null);
  const closeTimerRef = useRef(null);

  useEffect(() => {
    return () => {
      if (closeTimerRef.current) clearTimeout(closeTimerRef.current);
    };
  }, []);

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
    if (recipe) {
      if (closeTimerRef.current) {
        clearTimeout(closeTimerRef.current);
        closeTimerRef.current = null;
      }
      setClosing(false);
    }
  }, [recipe]);

  useEffect(() => {
    if (!recipe) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape") requestClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [recipe, requestClose]);

  useEffect(() => {
    setCheckedSteps({});
    setAdjustedRecipe(null);
    if (!recipe?.id) {
      setComparison(null);
      return undefined;
    }

    const controller = new AbortController();
    let cancelled = false;

    api
      .compareRecipeIngredients(recipe.id, selectedIngredients, controller.signal)
      .then((res) => {
        if (cancelled) return;
        setComparison(res);
        const initialSelection = {};
        for (const item of res.missing_ingredients || []) {
          initialSelection[item.normalized_name] = !item.is_optional;
        }
        setSelectedMissingMap(initialSelection);
      })
      .catch((err) => {
        if (!cancelled && err?.name !== "AbortError") setComparison(null);
      });

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [recipe?.id, selectedIngredients]);

  const availableSet = useMemo(() => {
    const src = comparison?.available_ingredients || recipe?.available_ingredients || [];
    return new Set(src.map((i) => i.normalized_name || i.name?.toLowerCase()));
  }, [comparison, recipe]);

  if (!recipe) return null;

  const missingItems = comparison?.missing_ingredients || recipe.missing_ingredients || [];
  const essentialMissingCount = (
    comparison?.essential_missing_ingredients || missingItems.filter((m) => !m.is_optional)
  ).length;
  const optionalMissingCount = (
    comparison?.optional_missing_ingredients || missingItems.filter((m) => m.is_optional)
  ).length;

  const toggleMissingCheckbox = (normName) => {
    setSelectedMissingMap((prev) => ({
      ...prev,
      [normName]: !prev[normName],
    }));
  };

  const selectedMissingItems = missingItems.filter(
    (item) => selectedMissingMap[item.normalized_name]
  );

  const handleYesAddToShoppingList = async () => {
    if (selectedMissingItems.length === 0) {
      onToast?.("Select at least one missing ingredient checkbox first.", "info");
      return;
    }
    setAddingToList(true);
    try {
      await onAddMissingAndGoToShopping(selectedMissingItems, recipe);
    } finally {
      setAddingToList(false);
    }
  };

  const handleSkipAndContinue = async () => {
    if (!recipe.id) {
      onStartCooking?.(recipe);
      return;
    }
    setAdapting(true);
    try {
      const adapted = await api.adaptRecipe(recipe.id, selectedIngredients);
      setAdjustedRecipe(adapted);
      onToast?.(
        adapted.can_prepare
          ? "Adjusted recipe ready using your available ingredients!"
          : "Essential ingredients missing — review required items below.",
        adapted.can_prepare ? "success" : "info"
      );
    } catch (err) {
      onToast?.(err.message || "Could not adapt recipe", "error");
    } finally {
      setAdapting(false);
    }
  };

  const toggleStep = (idx) => {
    setCheckedSteps((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  return (
    <div
      className={`modal-backdrop ${closing ? "is-closing" : ""}`}
      onClick={requestClose}
      role="dialog"
      aria-modal="true"
      aria-label={recipe.title}
    >
      <div
        className={`detail-sheet ${closing ? "is-closing" : ""}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="detail-hero">
          <RecipeImage
            src={recipe.image_url}
            alt={recipe.title}
            cuisine={recipe.cuisine}
            className="detail-hero-frame"
            eager
          />
          <button
            type="button"
            className="hero-icon-btn left"
            onClick={requestClose}
            aria-label="Close recipe details"
          >
            <X size={20} />
          </button>
          <button
            type="button"
            className={`hero-icon-btn right ${recipe.is_favorite ? "active" : ""}`}
            onClick={() => onToggleFavorite(recipe)}
            aria-label="Toggle favorite"
          >
            <Heart size={20} fill={recipe.is_favorite ? "currentColor" : "none"} />
          </button>
        </div>

        <div className="detail-content">
          <div className="detail-badges">
            <span className="cuisine-tag">{recipe.cuisine}</span>
            <span className="diet-tag-inline">{recipe.dietary_category}</span>
            {recipe.is_gluten_free && <span className="gf-tag">Gluten-Free</span>}
            {typeof (comparison?.match_percentage ?? recipe.match_percentage) === "number" && (
              <span className="match-inline">
                {comparison?.match_percentage ?? recipe.match_percentage}% Match
              </span>
            )}
          </div>

          <h2 className="detail-title">{recipe.title}</h2>
          <p className="detail-desc">{recipe.description}</p>

          <div className="stats-row">
            <div className="stat-box">
              <Clock size={16} />
              <strong>{recipe.prep_time_minutes}m</strong>
              <span>Prep</span>
            </div>
            <div className="stat-box">
              <ChefHat size={16} />
              <strong>{recipe.cook_time_minutes}m</strong>
              <span>Cook</span>
            </div>
            <div className="stat-box">
              <Users size={16} />
              <strong>{recipe.servings}</strong>
              <span>Servings</span>
            </div>
            <div className="stat-box">
              <Star size={16} />
              <strong>{recipe.difficulty}</strong>
              <span>Level</span>
            </div>
          </div>

          <div className="start-cooking-bar">
            <button
              type="button"
              className="btn-primary full"
              onClick={() => onStartCooking?.(recipe)}
            >
              <Play size={17} />
              <span>Start Cooking (Guided Assistant)</span>
            </button>
          </div>

          {/* Smart Ingredient Shopping Assistant */}
          <section className="shopping-assistant-box">
            <div className="section-head-row">
              <h3>
                <ShoppingCart size={17} className="text-green" /> Ingredients You May Need
              </h3>
              {missingItems.length > 0 && (
                <span className="count-badge">
                  {essentialMissingCount} essential • {optionalMissingCount} optional
                </span>
              )}
            </div>

            {missingItems.length === 0 ? (
              <div className="kitchen-ready-banner">
                <CheckCircle2 size={18} className="text-green" />
                <span>All ingredients are already available in your kitchen! Ready to cook.</span>
              </div>
            ) : (
              <>
                <div className="missing-cards-grid">
                  {missingItems.map((item) => {
                    const Icon = getIngredientIcon(item.category, item.name);
                    const checked = Boolean(selectedMissingMap[item.normalized_name]);
                    const isEssential = item.is_essential ?? !item.is_optional;

                    return (
                      <label
                        key={item.normalized_name || item.name}
                        className={`missing-item-card ${checked ? "checked" : ""}`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleMissingCheckbox(item.normalized_name)}
                        />
                        <span className="missing-item-icon">
                          <Icon size={18} />
                        </span>
                        <div className="missing-item-info">
                          <div className="missing-item-title-row">
                            <strong>{item.name}</strong>
                            <span
                              className={`necessity-badge ${
                                isEssential ? "essential" : "optional"
                              }`}
                            >
                              {isEssential ? "Essential" : "Optional"}
                            </span>
                          </div>
                          <span className="missing-item-qty">{item.quantity}</span>
                        </div>
                      </label>
                    );
                  })}
                </div>

                <div className="buy-question-card">
                  <p className="buy-question-title">
                    Would you like to buy the missing ingredients?
                  </p>
                  <div className="buy-choice-actions">
                    <button
                      type="button"
                      className="btn-primary"
                      onClick={handleYesAddToShoppingList}
                      disabled={addingToList || selectedMissingItems.length === 0}
                    >
                      <ShoppingCart size={16} />
                      <span>
                        {addingToList
                          ? "Adding..."
                          : `YES, ADD TO SHOPPING LIST (${selectedMissingItems.length})`}
                      </span>
                    </button>

                    <button
                      type="button"
                      className="btn-skip-outline"
                      onClick={handleSkipAndContinue}
                      disabled={adapting}
                    >
                      <SkipForward size={16} />
                      <span>{adapting ? "Adapting..." : "SKIP AND CONTINUE"}</span>
                    </button>
                  </div>
                </div>
              </>
            )}

            {/* Option B Result: Your Adjusted Recipe */}
            {adjustedRecipe && (
              <div className="adjusted-recipe-panel">
                <div className="section-head-row">
                  <h3>
                    <SlidersHorizontal size={17} className="text-green" /> Your Adjusted Recipe
                  </h3>
                  <span
                    className={`feasibility-pill ${
                      adjustedRecipe.can_prepare ? "ready" : "blocked"
                    }`}
                  >
                    {adjustedRecipe.can_prepare ? "Ready to Adapt" : "Essential Missing"}
                  </span>
                </div>

                {!adjustedRecipe.can_prepare ? (
                  <div className="essential-warning-box">
                    <AlertTriangle size={18} />
                    <div>
                      <strong>Cannot Prepare Authentically Without Core Ingredient(s)</strong>
                      <p>{adjustedRecipe.feasibility_message}</p>
                    </div>
                  </div>
                ) : (
                  <p className="adjusted-ok-note">{adjustedRecipe.feasibility_message}</p>
                )}

                <div className="adjusted-subgrid">
                  <div>
                    <h4>
                      Available Ingredients ({adjustedRecipe.available_ingredients.length})
                    </h4>
                    <ul className="compact-bullet-list">
                      {adjustedRecipe.available_ingredients.length === 0 ? (
                        <li className="muted-text">None selected in kitchen yet</li>
                      ) : (
                        adjustedRecipe.available_ingredients.map((i, idx) => (
                          <li key={idx}>
                            <CheckCircle2 size={14} className="text-green" /> {i.name} ({i.quantity})
                          </li>
                        ))
                      )}
                    </ul>
                  </div>

                  {adjustedRecipe.required_additional_ingredients?.length > 0 && (
                    <div>
                      <h4 className="text-red">
                        Required Additional Ingredients (
                        {adjustedRecipe.required_additional_ingredients.length})
                      </h4>
                      <ul className="compact-bullet-list">
                        {adjustedRecipe.required_additional_ingredients.map((i, idx) => (
                          <li key={idx}>
                            <AlertCircle size={14} className="text-red" /> {i.name} ({i.quantity})
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {adjustedRecipe.suggested_substitutions?.length > 0 && (
                    <div>
                      <h4>Suggested Substitutions</h4>
                      <ul className="compact-bullet-list">
                        {adjustedRecipe.suggested_substitutions.map((sub, idx) => (
                          <li key={idx}>
                            <strong>{sub.missing_ingredient}</strong> &rarr;{" "}
                            <span className="text-green">{sub.substitute}</span>
                            {sub.available_in_kitchen && (
                              <span className="pill-have">In Kitchen</span>
                            )}
                            <small className="sub-note">{sub.note}</small>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {adjustedRecipe.skipped_optional_ingredients?.length > 0 && (
                    <div>
                      <h4>Skipped Optional Ingredients</h4>
                      <p className="muted-text">
                        {adjustedRecipe.skipped_optional_ingredients
                          .map((o) => o.name)
                          .join(", ")}
                      </p>
                    </div>
                  )}
                </div>

                <h4>Adjusted Cooking Instructions</h4>
                <ol className="steps-list">
                  {adjustedRecipe.adjusted_instructions.map((step, idx) => (
                    <li key={`adj-${idx}`}>
                      <span className="step-num">{idx + 1}</span>
                      <p>{step}</p>
                    </li>
                  ))}
                </ol>

                <div className="adjusted-cta-row">
                  <button
                    type="button"
                    className="btn-primary full"
                    onClick={() =>
                      onStartCooking?.({
                        ...recipe,
                        instructions: adjustedRecipe.adjusted_instructions,
                        isAdjusted: true,
                      })
                    }
                  >
                    <ArrowRight size={16} />
                    <span>
                      {adjustedRecipe.can_prepare
                        ? "Start Cooking Adjusted Recipe"
                        : "Start Cooking Anyway (View Steps)"}
                    </span>
                  </button>
                </div>
              </div>
            )}
          </section>

          <DetailTimerCard
            recipeTitle={recipe.title}
            defaultMinutes={recipe.cook_time_minutes}
            onToast={onToast}
          />

          <section className="detail-section">
            <div className="section-head-row">
              <h3>All Recipe Ingredients ({recipe.ingredients?.length || 0})</h3>
            </div>

            <ul className="ingredient-list">
              {(recipe.ingredients || []).map((ing, idx) => {
                const key = ing.normalized_name || ing.name.toLowerCase();
                const isAvail = availableSet.has(key);
                return (
                  <li key={`${ing.name}-${idx}`} className={!isAvail ? "missing" : ""}>
                    <span className="ing-status-icon">
                      {isAvail ? (
                        <CheckCircle2 size={16} className="text-green" />
                      ) : (
                        <AlertCircle size={16} className="text-amber" />
                      )}
                    </span>
                    <span className="ing-name">
                      {ing.name}
                      {ing.is_optional ? " (optional)" : ""}
                    </span>
                    <span className="ing-qty">{ing.quantity}</span>
                    {isAvail && <span className="pill-have">Have</span>}
                  </li>
                );
              })}
            </ul>
          </section>

          <section className="detail-section">
            <h3>Step-by-Step Instructions</h3>
            <ol className="steps-list">
              {(recipe.instructions || []).map((step, idx) => {
                const done = Boolean(checkedSteps[idx]);
                return (
                  <li
                    key={idx}
                    className={done ? "step-done" : ""}
                    onClick={() => toggleStep(idx)}
                  >
                    <span className="step-num">
                      {done ? <Check size={14} /> : idx + 1}
                    </span>
                    <p>{step}</p>
                  </li>
                );
              })}
            </ol>
          </section>

          {recipe.cooking_tips?.length > 0 && (
            <section className="tips-box">
              <h4>
                <Lightbulb size={16} /> Chef&apos;s Cooking Tips
              </h4>
              <ul>
                {recipe.cooking_tips.map((tip, i) => (
                  <li key={i}>{tip}</li>
                ))}
              </ul>
            </section>
          )}

          {recipe.id && (
            <section className="rating-box">
              <div>
                <h4>Rate This Recipe</h4>
                <p className="muted-text">
                  Average: {recipe.average_rating || "No ratings yet"} (
                  {recipe.rating_count || 0} votes)
                </p>
              </div>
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
                      <Star size={22} fill={active ? "currentColor" : "none"} />
                    </button>
                  );
                })}
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  );
});

export default RecipeDetailModal;
