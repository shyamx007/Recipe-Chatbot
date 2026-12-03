import React, { memo, useMemo, useState } from "react";
import { Search, Clock, Flame, ChefHat, ArrowRight } from "lucide-react";
import { RecipeCard } from "../components/RecipeCard";
import { IngredientPicker } from "../components/IngredientPicker";

const CUISINES = [
  "all",
  "South Indian",
  "North Indian",
  "Chinese",
  "Italian",
  "Continental",
  "Mexican",
];

export const HomePage = memo(function HomePage({
  profile,
  allRecipes,
  recentRecipes,
  allIngredients,
  selectedIngredients,
  onAddIngredient,
  onRemoveIngredient,
  onClearIngredients,
  onOpenRecipe,
  onToggleFavorite,
  onGoToDiscover,
  onToast,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [activeCuisine, setActiveCuisine] = useState("all");
  const [maxTime, setMaxTime] = useState("all");

  const filteredRecipes = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const diet = (profile?.dietary_preference || "all").toLowerCase();
    return allRecipes.filter((r) => {
      if (activeCuisine !== "all" && r.cuisine !== activeCuisine) return false;
      if (maxTime !== "all" && r.total_time_minutes > Number(maxTime)) return false;
      if (diet === "vegan" && r.dietary_category !== "vegan") return false;
      if (diet === "vegetarian" && !["vegetarian", "vegan"].includes(r.dietary_category))
        return false;
      if (diet === "egg" && !["vegetarian", "vegan", "egg"].includes(r.dietary_category))
        return false;
      if (diet === "gluten-free" && !r.is_gluten_free) return false;
      if (q) {
        const hay = `${r.title} ${r.description} ${r.cuisine} ${(r.ingredients || [])
          .map((i) => i.name)
          .join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [allRecipes, searchQuery, activeCuisine, maxTime, profile?.dietary_preference]);

  const popularRecipes = useMemo(
    () => filteredRecipes.filter((r) => r.is_popular).slice(0, 8),
    [filteredRecipes]
  );

  const suggestedRecipes = useMemo(() => {
    const preferred = new Set((profile?.preferred_cuisines || []).map((c) => c.toLowerCase()));
    const sorted = [...filteredRecipes].sort((a, b) => {
      const aPref = preferred.has(a.cuisine.toLowerCase()) ? 1 : 0;
      const bPref = preferred.has(b.cuisine.toLowerCase()) ? 1 : 0;
      return bPref - aPref || b.average_rating - a.average_rating;
    });
    return sorted.slice(0, 12);
  }, [filteredRecipes, profile?.preferred_cuisines]);

  return (
    <div className="page-stack">
      <section className="hero-banner">
        <div className="hero-banner-top">
          <div>
            <span className="hero-eyebrow">
              <ChefHat size={14} /> RecipeBot AI
            </span>
            <h1>Hello, {profile?.name || "Home Chef"}!</h1>
            <p>Your Personal Smart Cooking Assistant. What&apos;s in your kitchen today?</p>
          </div>
        </div>

        <div className="hero-search-bar">
          <Search size={18} />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search recipes, cuisines, or ingredients..."
            aria-label="Search recipes or ingredients"
          />
        </div>
      </section>

      <section className="surface-card">
        <div className="section-head-row">
          <div>
            <h2>Quick Kitchen Pantry</h2>
            <p className="muted-text">Tap staples you have right now</p>
          </div>
          <button type="button" className="btn-primary-sm" onClick={onGoToDiscover}>
            <span>
              Match Recipes{" "}
              {selectedIngredients.length > 0 ? `(${selectedIngredients.length})` : ""}
            </span>
            <ArrowRight size={14} />
          </button>
        </div>

        <IngredientPicker
          allIngredients={allIngredients}
          selectedIngredients={selectedIngredients}
          onAddIngredient={onAddIngredient}
          onRemoveIngredient={onRemoveIngredient}
          onClearAll={onClearIngredients}
          onToast={onToast}
          compact
        />
      </section>

      <section className="filter-strip-wrap">
        <div className="pill-scroll">
          {CUISINES.map((c) => (
            <button
              key={c}
              type="button"
              className={`filter-pill ${activeCuisine === c ? "active" : ""}`}
              onClick={() => setActiveCuisine(c)}
            >
              {c === "all" ? "All Cuisines" : c}
            </button>
          ))}
        </div>
        <div className="time-filter-row">
          <Clock size={14} />
          <span>Max time:</span>
          {[
            { label: "Any", val: "all" },
            { label: "≤ 20m", val: "20" },
            { label: "≤ 30m", val: "30" },
            { label: "≤ 45m", val: "45" },
          ].map((opt) => (
            <button
              key={opt.val}
              type="button"
              className={`mini-pill ${maxTime === opt.val ? "active" : ""}`}
              onClick={() => setMaxTime(opt.val)}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </section>

      {recentRecipes.length > 0 && (
        <section>
          <div className="section-head-row">
            <h2>Recently Viewed</h2>
            <span className="count-badge">{recentRecipes.length}</span>
          </div>
          <div className="horizontal-scroll">
            {recentRecipes.map((r) => (
              <div key={`recent-${r.id}`} className="h-card-wrap">
                <RecipeCard
                  recipe={r}
                  onOpen={onOpenRecipe}
                  onToggleFavorite={onToggleFavorite}
                />
              </div>
            ))}
          </div>
        </section>
      )}

      <section>
        <div className="section-head-row">
          <h2>
            <Flame size={18} className="text-green" /> Popular Recipes
          </h2>
          <span className="count-badge">{popularRecipes.length}</span>
        </div>
        {popularRecipes.length === 0 ? (
          <div className="empty-state">
            No popular recipes match your current search or dietary filter.
          </div>
        ) : (
          <div className="recipe-grid">
            {popularRecipes.map((r) => (
              <RecipeCard
                key={`pop-${r.id}`}
                recipe={r}
                onOpen={onOpenRecipe}
                onToggleFavorite={onToggleFavorite}
              />
            ))}
          </div>
        )}
      </section>

      <section>
        <div className="section-head-row">
          <h2>Suggested For You</h2>
          <span className="count-badge">{suggestedRecipes.length}</span>
        </div>
        <div className="recipe-grid">
          {suggestedRecipes.map((r) => (
            <RecipeCard
              key={`sug-${r.id}`}
              recipe={r}
              onOpen={onOpenRecipe}
              onToggleFavorite={onToggleFavorite}
            />
          ))}
        </div>
      </section>
    </div>
  );
});

export default HomePage;
