import React, { memo, useCallback, useState } from "react";
import { Clock, Heart, Star, CheckCircle2, AlertTriangle } from "lucide-react";
import { RecipeImage } from "./RecipeImage";

const DIET_BADGE = {
  vegan: { label: "Vegan", cls: "badge-vegan" },
  vegetarian: { label: "Veg", cls: "badge-veg" },
  egg: { label: "Egg", cls: "badge-egg" },
  "non-vegetarian": { label: "Non-Veg", cls: "badge-nonveg" },
};

const DIFFICULTY_DOT = {
  easy: "diff-easy",
  medium: "diff-medium",
  hard: "diff-hard",
};

export const RecipeCard = memo(function RecipeCard({
  recipe,
  onOpen,
  onToggleFavorite,
  showMatch = false,
}) {
  const [heartAnimating, setHeartAnimating] = useState(false);

  const diet = DIET_BADGE[recipe.dietary_category] || DIET_BADGE.vegetarian;
  const diffCls = DIFFICULTY_DOT[(recipe.difficulty || "easy").toLowerCase()] || "diff-easy";
  const matchPct = recipe.match_percentage;
  const missingList = recipe.missing_ingredients || [];
  const availableList = recipe.available_ingredients || [];

  const handleCardOpen = useCallback(() => {
    onOpen(recipe);
  }, [onOpen, recipe]);

  const handleFavClick = useCallback(
    (e) => {
      e.stopPropagation();
      setHeartAnimating(true);
      setTimeout(() => setHeartAnimating(false), 260);
      onToggleFavorite(recipe);
    },
    [onToggleFavorite, recipe]
  );

  const handleKeyDown = useCallback(
    (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        onOpen(recipe);
      }
    },
    [onOpen, recipe]
  );

  return (
    <article
      className="recipe-card"
      onClick={handleCardOpen}
      role="button"
      tabIndex={0}
      onKeyDown={handleKeyDown}
    >
      <div className="recipe-card-media">
        <RecipeImage
          src={recipe.image_url}
          alt={recipe.title}
          cuisine={recipe.cuisine}
          className="card-img-aspect"
        />
        <button
          type="button"
          className={`fav-pill ${recipe.is_favorite ? "active" : ""} ${
            heartAnimating ? "is-popping" : ""
          }`}
          onClick={handleFavClick}
          aria-label={recipe.is_favorite ? "Remove from favorites" : "Add to favorites"}
          aria-pressed={Boolean(recipe.is_favorite)}
        >
          <Heart size={16} fill={recipe.is_favorite ? "currentColor" : "none"} />
        </button>

        <span className={`diet-pill ${diet.cls}`}>{diet.label}</span>

        {showMatch && typeof matchPct === "number" && (
          <span
            className={`match-pill ${
              matchPct >= 75 ? "match-high" : matchPct >= 45 ? "match-mid" : "match-low"
            }`}
          >
            {matchPct}% Match
          </span>
        )}
      </div>

      <div className="recipe-card-body">
        <div className="recipe-meta-top">
          <span className="cuisine-tag">{recipe.cuisine}</span>
          {recipe.is_gluten_free && <span className="gf-tag">GF</span>}
          {recipe.average_rating > 0 && (
            <span className="rating-inline">
              <Star size={12} fill="currentColor" /> {recipe.average_rating}
            </span>
          )}
        </div>

        <h3 className="recipe-title">{recipe.title}</h3>
        <p className="recipe-desc">{recipe.description}</p>

        {showMatch && (availableList.length > 0 || missingList.length > 0) && (
          <div className="match-breakdown">
            <span className="avail-chip">
              <CheckCircle2 size={12} /> {availableList.length} available
            </span>
            <span className={`miss-chip ${missingList.length === 0 ? "none" : ""}`}>
              {missingList.length === 0 ? (
                "Ready!"
              ) : (
                <>
                  <AlertTriangle size={12} /> {missingList.length} missing
                </>
              )}
            </span>
          </div>
        )}

        <div className="recipe-card-footer">
          <span className="footer-meta-item">
            <Clock size={13} /> {recipe.total_time_minutes} min
          </span>
          <span className="footer-meta-item">
            <span className={`diff-dot ${diffCls}`} aria-hidden="true" />
            {recipe.difficulty}
          </span>
          <span className="servings-pill">{recipe.servings} srv</span>
        </div>
      </div>
    </article>
  );
});
