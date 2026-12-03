import React, { memo } from "react";
import { SlidersHorizontal, Search, Loader2, WifiOff, RotateCcw } from "lucide-react";
import { IngredientPicker } from "../components/IngredientPicker";
import { RecipeCard } from "../components/RecipeCard";

const DIETARY_OPTIONS = [
  { value: "all", label: "All Diets" },
  { value: "vegetarian", label: "Vegetarian" },
  { value: "vegan", label: "Vegan" },
  { value: "egg", label: "Egg" },
  { value: "non-vegetarian", label: "Non-Veg" },
  { value: "gluten-free", label: "Gluten-Free" },
];

const CUISINES = [
  "all",
  "South Indian",
  "North Indian",
  "Chinese",
  "Italian",
  "Continental",
  "Mexican",
];

export const DiscoverPage = memo(function DiscoverPage({
  allIngredients,
  selectedIngredients,
  onAddIngredient,
  onRemoveIngredient,
  onClearIngredients,
  dietaryFilter,
  onChangeDietaryFilter,
  cuisineFilter,
  onChangeCuisineFilter,
  maxTimeFilter,
  onChangeMaxTimeFilter,
  allergies,
  suggestions,
  loading,
  offlineMode,
  onRunMatch,
  onResetFilters,
  onOpenRecipe,
  onToggleFavorite,
  onToast,
}) {
  return (
    <div className="page-stack">
      <section className="surface-card">
        <div className="section-head-row">
          <div>
            <h1>Discover Recipes</h1>
            <p className="muted-text">
              Select available ingredients to rank matching recipes safely
            </p>
          </div>
          {offlineMode && (
            <span className="offline-badge">
              <WifiOff size={13} /> Offline DB
            </span>
          )}
        </div>

        <IngredientPicker
          allIngredients={allIngredients}
          selectedIngredients={selectedIngredients}
          onAddIngredient={onAddIngredient}
          onRemoveIngredient={onRemoveIngredient}
          onClearAll={onClearIngredients}
          onToast={onToast}
        />
      </section>

      <section className="surface-card">
        <div className="section-head-row">
          <h3>
            <SlidersHorizontal size={16} /> Dietary &amp; Cuisine Filters
          </h3>
          {allergies?.length > 0 && (
            <span className="allergy-guard-tag">Excluding: {allergies.join(", ")}</span>
          )}
        </div>

        <div className="filter-group">
          <label>Dietary Preference</label>
          <div className="pill-scroll">
            {DIETARY_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                className={`filter-pill ${dietaryFilter === opt.value ? "active" : ""}`}
                onClick={() => onChangeDietaryFilter(opt.value)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="filter-group">
          <label>Cuisine</label>
          <div className="pill-scroll">
            {CUISINES.map((c) => (
              <button
                key={c}
                type="button"
                className={`filter-pill ${cuisineFilter === c ? "active" : ""}`}
                onClick={() => onChangeCuisineFilter(c)}
              >
                {c === "all" ? "All Cuisines" : c}
              </button>
            ))}
          </div>
        </div>

        <div className="filter-group">
          <label>Preparation &amp; Cooking Time</label>
          <div className="time-filter-row">
            {[
              { label: "Any Time", val: "" },
              { label: "Quick ≤ 20m", val: "20" },
              { label: "Under 30m", val: "30" },
              { label: "Under 45m", val: "45" },
            ].map((t) => (
              <button
                key={t.label}
                type="button"
                className={`mini-pill ${maxTimeFilter === t.val ? "active" : ""}`}
                onClick={() => onChangeMaxTimeFilter(t.val)}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        <button
          type="button"
          className="btn-primary full"
          onClick={onRunMatch}
          disabled={loading}
        >
          {loading ? <Loader2 size={17} className="spin" /> : <Search size={17} />}
          <span>{loading ? "Matching Recipes..." : "Find Matching Recipes"}</span>
        </button>
      </section>

      <section>
        <div className="section-head-row">
          <h2>Recommended Matches ({suggestions.length})</h2>
        </div>

        {loading ? (
          <div className="loading-card">
            <Loader2 size={24} className="spin text-green" />
            <span>Ranking recipes by ingredient availability...</span>
          </div>
        ) : suggestions.length === 0 ? (
          <div className="empty-state">
            <p>No database recipes matched those exact filters and ingredients.</p>
            <button type="button" className="btn-secondary-sm" onClick={onResetFilters}>
              <RotateCcw size={15} /> Reset Filters
            </button>
          </div>
        ) : (
          <div className="recipe-grid">
            {suggestions.map((recipe) => (
              <RecipeCard
                key={recipe.id}
                recipe={recipe}
                showMatch
                onOpen={onOpenRecipe}
                onToggleFavorite={onToggleFavorite}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
});

export default DiscoverPage;
