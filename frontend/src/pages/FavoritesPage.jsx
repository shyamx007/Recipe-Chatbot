import React, { memo } from "react";
import { Heart } from "lucide-react";
import { RecipeCard } from "../components/RecipeCard";

export const FavoritesPage = memo(function FavoritesPage({
  favorites,
  onOpenRecipe,
  onToggleFavorite,
}) {
  return (
    <div className="page-stack">
      <section className="section-header-card">
        <div className="section-head-row">
          <div>
            <h1>Favorites</h1>
            <p className="muted-text">Recipes you have bookmarked for quick access</p>
          </div>
          <span className="count-badge">{favorites.length}</span>
        </div>
      </section>

      {favorites.length === 0 ? (
        <div className="empty-state">
          <Heart size={32} className="text-green" />
          <h3>No Favorite Recipes Yet</h3>
          <p>Tap the heart icon on any recipe card to save it here permanently.</p>
        </div>
      ) : (
        <div className="recipe-grid">
          {favorites.map((r) => (
            <RecipeCard
              key={`fav-${r.id}`}
              recipe={r}
              onOpen={onOpenRecipe}
              onToggleFavorite={onToggleFavorite}
            />
          ))}
        </div>
      )}
    </div>
  );
});

export default FavoritesPage;
