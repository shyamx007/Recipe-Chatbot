/**
 * Offline client-side fallback recommendation engine using locally cached SQLite data.
 * Ensures Method 1 recommendations work even without internet after initial sync.
 */

const ALLERGY_MAP = {
  dairy: ["milk", "curd", "paneer", "ghee", "cheese", "butter", "cream", "dairy"],
  milk: ["milk", "curd", "paneer", "ghee", "cheese", "butter", "cream", "dairy"],
  egg: ["egg", "eggs"],
  eggs: ["egg", "eggs"],
  fish: ["fish", "seafood"],
  seafood: ["fish", "seafood", "shrimp", "prawn"],
  nuts: ["cashew", "cashews", "peanut", "peanuts", "almond", "almonds", "walnut", "nuts"],
  peanuts: ["peanut", "peanuts", "nuts"],
  peanut: ["peanut", "peanuts", "nuts"],
  gluten: ["wheat", "all-purpose flour", "semolina", "noodles", "pasta", "bread", "gluten"],
  wheat: ["wheat", "all-purpose flour", "semolina", "noodles", "pasta", "gluten"],
  soy: ["soy sauce", "soy", "tofu"],
};

const ALIASES = {
  chilli: "green chilli",
  chillies: "green chilli",
  "green chili": "green chilli",
  "green chilies": "green chilli",
  "hari mirch": "green chilli",
  yogurt: "curd",
  yoghurt: "curd",
  dahi: "curd",
  "cottage cheese": "paneer",
  atta: "wheat",
  "whole wheat flour": "wheat",
  "wheat flour": "wheat",
  maida: "all-purpose flour",
  flour: "all-purpose flour",
  besan: "gram flour",
  cilantro: "coriander leaves",
  coriander: "coriander leaves",
  dhaniya: "coriander leaves",
  potatoes: "potato",
  aloo: "potato",
  tomatoes: "tomato",
  tamatar: "tomato",
  onions: "onion",
  pyaz: "onion",
  carrots: "carrot",
  gajar: "carrot",
  "green peas": "peas",
  matar: "peas",
  eggs: "egg",
  anda: "egg",
  palak: "spinach",
  bhindi: "bhindi",
  okra: "bhindi",
  ladyfinger: "bhindi",
  chana: "chickpeas",
  "kidney beans": "rajma",
  dal: "toor dal",
  lentils: "toor dal",
  "basmati rice": "rice",
  "cooked rice": "rice",
};

function norm(val) {
  const cleaned = String(val || "")
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (!cleaned) return "";
  if (ALIASES[cleaned]) return ALIASES[cleaned];
  if (
    cleaned.endsWith("s") &&
    cleaned.length > 3 &&
    !/(ss|peas|beans|leaves|seeds|spices|oats)$/.test(cleaned)
  ) {
    const singular = cleaned.slice(0, -1);
    if (ALIASES[singular]) return ALIASES[singular];
    return singular;
  }
  return cleaned;
}

export function violatesDiet(recipe, pref) {
  const p = (pref || "all").toLowerCase();
  const cat = (recipe?.dietary_category || "").toLowerCase();
  if (p === "all" || p === "non-vegetarian" || p === "") return false;
  if (p === "vegan") return cat !== "vegan";
  if (p === "vegetarian") return cat !== "vegetarian" && cat !== "vegan";
  if (p === "egg") return !["vegetarian", "vegan", "egg"].includes(cat);
  if (p === "gluten-free") return !recipe?.is_gluten_free;
  return false;
}

export function violatesAllergy(recipe, allergies = []) {
  if (!allergies?.length) return false;
  const rAllergens = new Set((recipe?.allergens || []).map((a) => a.toLowerCase().trim()));
  const rIngNorms = (recipe?.ingredients || []).map((i) =>
    (i.normalized_name || norm(i.name)).toLowerCase()
  );
  const rIngRaw = (recipe?.ingredients || []).map((i) => (i.name || "").toLowerCase());

  for (const raw of allergies) {
    const key = norm(raw) || String(raw || "").toLowerCase().trim();
    if (!key) continue;
    const tokens = ALLERGY_MAP[key] || [key];
    for (const t of tokens) {
      if (
        rAllergens.has(t) ||
        rIngNorms.some((ing) => ing === t || ing.includes(t)) ||
        rIngRaw.some((ing) => ing.includes(t))
      ) {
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

  const reqTotal = Math.max(
    (recipe?.ingredients || []).filter((i) => !i.is_optional).length,
    1
  );
  const reqMatched = available.filter((i) => !i.is_optional).length;
  const matchPct = userSet.length
    ? Math.min(100, Math.round((reqMatched / reqTotal) * 100))
    : 0;

  return {
    recipe_id: recipe.id,
    recipe_title: recipe.title,
    match_percentage: matchPct,
    available_ingredients: available,
    missing_ingredients: missing,
    essential_missing_ingredients: essentialMissing,
    optional_missing_ingredients: optionalMissing,
    offline: true,
  };
}
