/**
 * Offline client-side fallback recommendation engine using locally cached SQLite data.
 * Ensures Method 1 recommendations work even without internet after initial sync.
 */

const ALLERGY_MAP = {
  dairy: ["milk", "curd", "paneer", "ghee", "cheese", "butter", "cream", "dairy"],
  milk: ["milk", "curd", "paneer", "ghee", "cheese", "butter", "cream", "dairy"],
  egg: ["egg", "eggs"],
  fish: ["fish", "seafood"],
  nuts: ["cashew", "cashews", "peanut", "peanuts", "almond", "nuts"],
  gluten: ["wheat", "all-purpose flour", "semolina", "noodles", "pasta", "gluten"],
  soy: ["soy sauce", "soy"],
};

function norm(val) {
  return String(val || "").toLowerCase().trim().replace(/s$/, "");
}

function violatesDiet(recipe, pref) {
  const p = (pref || "all").toLowerCase();
  const cat = (recipe.dietary_category || "").toLowerCase();
  if (p === "all" || p === "non-vegetarian") return false;
  if (p === "vegan") return cat !== "vegan";
  if (p === "vegetarian") return cat !== "vegetarian" && cat !== "vegan";
  if (p === "egg") return !["vegetarian", "vegan", "egg"].includes(cat);
  if (p === "gluten-free") return !recipe.is_gluten_free;
  return false;
}

function violatesAllergy(recipe, allergies = []) {
  if (!allergies.length) return false;
  const rAllergens = new Set((recipe.allergens || []).map((a) => a.toLowerCase()));
  const rIngs = (recipe.ingredients || []).map((i) => i.normalized_name.toLowerCase());

  for (const raw of allergies) {
    const key = raw.toLowerCase().trim();
    const tokens = ALLERGY_MAP[key] || [key];
    for (const t of tokens) {
      if (rAllergens.has(t) || rIngs.some((ing) => ing.includes(t))) {
        return true;
      }
    }
  }
  return false;
}

export function matchRecipesLocally(recipes, params = {}) {
  const userSet = (params.ingredients || []).map(norm).filter(Boolean);
  const query = (params.search_query || "").toLowerCase().trim();
  const cuisine = (params.cuisine || "all").toLowerCase();
  const maxTime = params.max_prep_time || null;

  const matched = [];
  for (const recipe of recipes) {
    if (cuisine !== "all" && recipe.cuisine.toLowerCase() !== cuisine) continue;
    if (maxTime && recipe.total_time_minutes > maxTime) continue;
    if (violatesDiet(recipe, params.dietary_preference)) continue;
    if (violatesAllergy(recipe, params.allergies)) continue;
    if (query) {
      const hay = `${recipe.title} ${recipe.description} ${recipe.cuisine}`.toLowerCase();
      if (!hay.includes(query)) continue;
    }

    const available = [];
    const missing = [];
    let reqTotal = 0;
    let reqMatched = 0;

    for (const ing of recipe.ingredients || []) {
      const ingNorm = norm(ing.normalized_name || ing.name);
      if (!ing.is_optional) reqTotal += 1;
      const hit = userSet.some((u) => ingNorm.includes(u) || u.includes(ingNorm));
      if (hit) {
        available.push(ing);
        if (!ing.is_optional) reqMatched += 1;
      } else {
        missing.push(ing);
      }
    }

    if (userSet.length > 0 && available.length === 0) continue;
    const matchPct = userSet.length
      ? Math.min(100, Math.round((reqMatched / Math.max(reqTotal, 1)) * 100))
      : recipe.is_popular
        ? 100
        : 80;

    matched.push({
      ...recipe,
      match_percentage: matchPct,
      available_ingredients: available,
      missing_ingredients: missing,
      missing_count: missing.length,
    });
  }

  matched.sort((a, b) => b.match_percentage - a.match_percentage || a.missing_count - b.missing_count);
  return matched;
}

export function compareRecipeLocally(recipe, availableIngredients = []) {
  const userSet = (availableIngredients || []).map(norm).filter(Boolean);
  const available = [];
  const missing = [];
  const essentialMissing = [];
  const optionalMissing = [];

  for (const ing of recipe?.ingredients || []) {
    const ingNorm = norm(ing.normalized_name || ing.name);
    const hit = userSet.some((u) => ingNorm.includes(u) || u.includes(ingNorm));
    const enriched = { ...ing, is_essential: !ing.is_optional };
    if (hit) {
      available.push(enriched);
    } else {
      missing.push(enriched);
      if (ing.is_optional) optionalMissing.push(enriched);
      else essentialMissing.push(enriched);
    }
  }

  return {
    recipe_id: recipe.id,
    recipe_title: recipe.title,
    available_ingredients: available,
    missing_ingredients: missing,
    essential_missing_ingredients: essentialMissing,
    optional_missing_ingredients: optionalMissing,
    offline: true,
  };
}
