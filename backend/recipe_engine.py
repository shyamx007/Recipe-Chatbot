"""Database-backed recipe recommendation and ingredient-matching engine."""

import json
from typing import Any, Optional

from database import db_session, serialize_recipe_row, serialize_recipe_rows
from services.normalizer import normalize_ingredient

ALLERGY_KEYWORDS: dict[str, set[str]] = {
    "dairy": {"milk", "curd", "paneer", "ghee", "cheese", "butter", "cream", "dairy"},
    "milk": {"milk", "curd", "paneer", "ghee", "cheese", "butter", "cream", "dairy"},
    "egg": {"egg", "eggs"},
    "eggs": {"egg", "eggs"},
    "fish": {"fish", "seafood"},
    "seafood": {"fish", "seafood", "shrimp", "prawn"},
    "nuts": {"cashew", "cashews", "peanut", "peanuts", "almond", "almonds", "walnut", "nuts"},
    "peanuts": {"peanut", "peanuts", "nuts"},
    "peanut": {"peanut", "peanuts", "nuts"},
    "gluten": {"wheat", "all-purpose flour", "semolina", "noodles", "pasta", "bread", "gluten"},
    "wheat": {"wheat", "all-purpose flour", "semolina", "noodles", "pasta", "gluten"},
    "soy": {"soy sauce", "soy", "tofu"},
}


def _violates_diet(recipe: dict[str, Any], dietary_preference: str) -> bool:
    """Return True if a recipe violates the user's dietary restriction."""
    pref = (dietary_preference or "all").strip().lower()
    cat = recipe["dietary_category"].lower()

    if pref in ("all", "non-vegetarian", ""):
        return False
    if pref == "vegan":
        return cat != "vegan"
    if pref == "vegetarian":
        return cat not in ("vegetarian", "vegan")
    if pref == "egg":
        return cat not in ("vegetarian", "vegan", "egg")
    if pref == "gluten-free":
        return not recipe["is_gluten_free"]
    return False


def _violates_allergies(recipe: dict[str, Any], allergies: list[str]) -> bool:
    """Return True if a recipe contains any declared allergen or matching ingredient."""
    if not allergies:
        return False

    recipe_allergens = {a.strip().lower() for a in recipe.get("allergens", [])}
    recipe_ing_names = {ing["normalized_name"].lower() for ing in recipe.get("ingredients", [])}
    recipe_raw_names = {ing["name"].lower() for ing in recipe.get("ingredients", [])}

    for raw_allergy in allergies:
        allergy = normalize_ingredient(raw_allergy) or raw_allergy.strip().lower()
        if not allergy:
            continue

        expanded = ALLERGY_KEYWORDS.get(allergy, {allergy})
        if expanded & recipe_allergens:
            return True
        if expanded & recipe_ing_names:
            return True
        for token in expanded:
            if any(token in raw_name for raw_name in recipe_raw_names):
                return True
    return False


def suggest_recipes(
    ingredients: list[str],
    dietary_preference: str = "all",
    allergies: Optional[list[str]] = None,
    cuisine: str = "all",
    max_prep_time: Optional[int] = None,
    search_query: str = "",
    limit: int = 30,
    user_id: int = 1,
    log_history: bool = True,
    db_path: Optional[str] = None,
) -> list[dict[str, Any]]:
    """
    Match user-available ingredients against recipes in SQLite,
    enforce dietary/allergy restrictions, calculate match percentage,
    and rank by ingredient match score.
    """
    allergies = allergies or []
    user_norm_set = {
        norm
        for item in ingredients
        if (norm := normalize_ingredient(item))
    }

    query_lower = search_query.strip().lower()
    cuisine_norm = cuisine.strip().lower()

    with db_session(db_path) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY is_popular DESC, id ASC").fetchall()
        serialized_recipes = serialize_recipe_rows(conn, rows, user_id=user_id)
        results: list[dict[str, Any]] = []

        for recipe in serialized_recipes:

            if cuisine_norm and cuisine_norm != "all":
                if recipe["cuisine"].lower() != cuisine_norm:
                    continue

            if max_prep_time is not None and recipe["total_time_minutes"] > max_prep_time:
                continue

            if _violates_diet(recipe, dietary_preference):
                continue

            if _violates_allergies(recipe, allergies):
                continue

            if query_lower:
                haystack = " ".join(
                    [
                        recipe["title"].lower(),
                        recipe["description"].lower(),
                        recipe["cuisine"].lower(),
                        " ".join(ing["name"].lower() for ing in recipe["ingredients"]),
                    ]
                )
                if query_lower not in haystack:
                    continue

            required_ings = [i for i in recipe["ingredients"] if not i["is_optional"]]
            optional_ings = [i for i in recipe["ingredients"] if i["is_optional"]]

            available_list: list[dict[str, Any]] = []
            missing_list: list[dict[str, Any]] = []
            matched_required = 0
            matched_optional = 0

            for ing in recipe["ingredients"]:
                ing_norm = ing["normalized_name"]
                is_matched = ing_norm in user_norm_set or any(
                    u in ing_norm or ing_norm in u for u in user_norm_set if len(u) >= 3
                )
                if is_matched:
                    available_list.append(ing)
                    if ing["is_optional"]:
                        matched_optional += 1
                    else:
                        matched_required += 1
                else:
                    missing_list.append(ing)

            total_required = max(len(required_ings), 1)
            if user_norm_set:
                base_pct = (matched_required / total_required) * 100.0
                optional_bonus = (matched_optional / max(len(optional_ings), 1)) * 5.0 if optional_ings else 0.0
                match_pct = min(100, round(base_pct + (optional_bonus if base_pct < 100 else 0)))
                # Exclude zero-match recipes when user explicitly selected ingredients
                if matched_required == 0 and matched_optional == 0:
                    continue
            else:
                match_pct = 100 if recipe["is_popular"] else 80

            missing_required_count = sum(1 for m in missing_list if not m["is_optional"])

            recipe["match_percentage"] = match_pct
            recipe["available_ingredients"] = available_list
            recipe["missing_ingredients"] = missing_list
            recipe["missing_count"] = len(missing_list)
            recipe["missing_required_count"] = missing_required_count
            results.append(recipe)

        if user_norm_set:
            results.sort(
                key=lambda r: (
                    -r["match_percentage"],
                    r["missing_required_count"],
                    -len(r["available_ingredients"]),
                    r["total_time_minutes"],
                    -int(r["is_popular"]),
                )
            )
        else:
            results.sort(
                key=lambda r: (
                    -int(r["is_popular"]),
                    -r["average_rating"],
                    r["total_time_minutes"],
                )
            )

        trimmed = results[:limit]

        if log_history and (ingredients or query_lower):
            conn.execute(
                """
                INSERT INTO search_history (user_id, query, ingredients_json, dietary_filter, cuisine_filter, result_count)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    search_query.strip(),
                    json.dumps(sorted(user_norm_set)),
                    dietary_preference,
                    cuisine,
                    len(trimmed),
                ),
            )

        return trimmed


SUBSTITUTION_RULES: dict[str, dict[str, Any]] = {
    "ghee": {
        "substitute": "Butter or Cooking Oil",
        "candidates": ["butter", "oil"],
        "note": "Use an equal amount of neutral cooking oil or unsalted butter.",
    },
    "oil": {
        "substitute": "Ghee or Butter",
        "candidates": ["ghee", "butter"],
        "note": "Use ghee or melted butter in the same quantity.",
    },
    "curd": {
        "substitute": "Buttermilk or Milk + Lemon Juice",
        "candidates": ["milk", "lemon"],
        "note": "Whisk 1 cup milk with 1 tbsp lemon juice and rest 5 minutes.",
    },
    "milk": {
        "substitute": "Coconut Milk, Plant Milk, or Diluted Curd",
        "candidates": ["coconut", "curd"],
        "note": "Use coconut milk or thin curd/water blend in equal volume.",
    },
    "paneer": {
        "substitute": "Firm Tofu or Halloumi",
        "candidates": ["tofu", "cheese"],
        "note": "Pressed firm tofu absorbs spices well in place of paneer.",
    },
    "cheese": {
        "substitute": "Crumbled Paneer or Nutritional Yeast",
        "candidates": ["paneer"],
        "note": "Grated/crumbled paneer with a pinch of salt provides mild richness.",
    },
    "lemon": {
        "substitute": "White Vinegar or Tamarind Pulp",
        "candidates": ["vinegar", "tamarind"],
        "note": "Use half the amount of vinegar or tangy tamarind water.",
    },
    "green chilli": {
        "substitute": "Red Chilli Powder or Black Pepper",
        "candidates": ["spices"],
        "note": "Substitute 1/2 tsp red chilli powder or cracked pepper per chilli.",
    },
    "ginger": {
        "substitute": "Dry Ginger Powder (Sonth) or Garlic",
        "candidates": ["garlic", "spices"],
        "note": "Use 1/4 tsp dry ginger powder per inch of fresh ginger.",
    },
    "garlic": {
        "substitute": "Asafoetida (Hing) + Ginger",
        "candidates": ["ginger", "spices"],
        "note": "A pinch of hing with extra ginger gives savory depth without garlic.",
    },
    "coriander leaves": {
        "substitute": "Fresh Mint, Parsley, or Kasuri Methi",
        "candidates": ["mint", "curry leaves"],
        "note": "Skip or finish with dried herbs/mint for fresh aroma.",
    },
    "curry leaves": {
        "substitute": "Bay Leaf or Coriander Stems",
        "candidates": ["coriander leaves", "spices"],
        "note": "Omit or temper with 1 bay leaf for subtle fragrance.",
    },
    "mustard seeds": {
        "substitute": "Cumin Seeds",
        "candidates": ["spices"],
        "note": "Temper with cumin seeds for a warm nutty aroma.",
    },
    "coconut": {
        "substitute": "Cashew Paste or Milk + Cream",
        "candidates": ["cashews", "milk"],
        "note": "Soaked blended cashews mimic coconut richness in curries.",
    },
    "cashews": {
        "substitute": "Blanched Almonds, Peanuts, or Milk Cream",
        "candidates": ["peanuts", "milk"],
        "note": "Use soaked almonds or a splash of milk/cream for body.",
    },
    "peanuts": {
        "substitute": "Cashews or Roasted Chana Dal",
        "candidates": ["cashews", "chana dal"],
        "note": "Use roasted chana dal or cashews for crunch.",
    },
    "all-purpose flour": {
        "substitute": "Whole Wheat Flour (Atta)",
        "candidates": ["wheat"],
        "note": "Whole wheat flour works 1:1 with slightly heartier texture.",
    },
    "wheat": {
        "substitute": "All-Purpose Flour or Rice Flour",
        "candidates": ["all-purpose flour", "rice"],
        "note": "Substitute with all-purpose flour for doughs/wraps.",
    },
    "soy sauce": {
        "substitute": "Worcestershire Sauce or Salt + Vinegar + Sugar",
        "candidates": ["vinegar"],
        "note": "Mix 1 tbsp vinegar, 1/2 tsp sugar, and a pinch of salt for quick umami.",
    },
    "capsicum": {
        "substitute": "Finely Diced Carrot or Onion",
        "candidates": ["carrot", "onion"],
        "note": "Extra carrot or onion preserves stir-fry crunch.",
    },
    "onion": {
        "substitute": "Spring Onion or Asafoetida (Hing) + Tomato",
        "candidates": ["spring onion", "tomato", "spices"],
        "note": "Skip onion and bloom a pinch of hing in hot oil before spices.",
    },
    "spices": {
        "substitute": "Basic Salt, Pepper, and Available Kitchen Herbs",
        "candidates": ["green chilli", "garlic", "ginger"],
        "note": "Season with salt, black pepper, and fresh aromatics on hand.",
    },
}


def _match_ingredient(ing_norm: str, user_norm_set: set[str]) -> bool:
    return ing_norm in user_norm_set or any(
        u in ing_norm or ing_norm in u for u in user_norm_set if len(u) >= 3
    )


def _build_recipe_comparison(
    recipe: dict[str, Any],
    available_ingredients: list[str],
) -> dict[str, Any]:
    """Classify recipe ingredients against available kitchen ingredients."""
    user_norm_set = {
        norm
        for item in available_ingredients
        if (norm := normalize_ingredient(item))
    }

    available_list: list[dict[str, Any]] = []
    missing_list: list[dict[str, Any]] = []
    essential_missing: list[dict[str, Any]] = []
    optional_missing: list[dict[str, Any]] = []

    for ing in recipe["ingredients"]:
        enriched = {
            **ing,
            "is_essential": not ing["is_optional"],
        }
        if _match_ingredient(ing["normalized_name"], user_norm_set):
            available_list.append(enriched)
        else:
            missing_list.append(enriched)
            if ing["is_optional"]:
                optional_missing.append(enriched)
            else:
                essential_missing.append(enriched)

    total_required = max(sum(1 for i in recipe["ingredients"] if not i["is_optional"]), 1)
    matched_required = sum(1 for i in available_list if not i["is_optional"])
    match_pct = min(100, round((matched_required / total_required) * 100)) if user_norm_set else 0

    return {
        "recipe_id": recipe["id"],
        "recipe_title": recipe["title"],
        "match_percentage": match_pct,
        "available_ingredients": available_list,
        "missing_ingredients": missing_list,
        "essential_missing_ingredients": essential_missing,
        "optional_ingredients": [
            {**i, "is_essential": False}
            for i in recipe["ingredients"]
            if i["is_optional"]
        ],
        "optional_missing_ingredients": optional_missing,
    }


def compare_recipe_ingredients(
    recipe_id: int,
    available_ingredients: list[str],
    user_id: int = 1,
    db_path: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """
    Compare a recipe's ingredients against the user's kitchen inventory and classify
    into available, missing, essential missing, and optional missing ingredients.
    """
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not row:
            return None
        recipe = serialize_recipe_row(conn, row, user_id=user_id)

    return _build_recipe_comparison(recipe, available_ingredients)


def adapt_recipe_with_available(
    recipe_id: int,
    available_ingredients: list[str],
    user_id: int = 1,
    db_path: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """
    Recalculate a recipe when the user skips purchasing missing ingredients.
    Safely adapts optional steps, suggests verified substitutes where valid, and
    explicitly flags when an essential ingredient has no suitable substitute.
    """
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not row:
            return None
        recipe = serialize_recipe_row(conn, row, user_id=user_id)

    comparison = _build_recipe_comparison(recipe, available_ingredients)

    user_norm_set = {
        norm
        for item in available_ingredients
        if (norm := normalize_ingredient(item))
    }

    suggested_substitutions: list[dict[str, Any]] = []
    unsubstitutable_essentials: list[dict[str, Any]] = []
    skipped_optionals: list[dict[str, Any]] = list(comparison["optional_missing_ingredients"])

    for missing in comparison["essential_missing_ingredients"]:
        norm = missing["normalized_name"]
        rule = SUBSTITUTION_RULES.get(norm)
        if rule:
            in_kitchen = any(
                _match_ingredient(cand, user_norm_set) for cand in rule["candidates"]
            )
            suggested_substitutions.append(
                {
                    "missing_ingredient": missing["name"],
                    "quantity": missing["quantity"],
                    "substitute": rule["substitute"],
                    "note": rule["note"],
                    "available_in_kitchen": in_kitchen,
                }
            )
        else:
            unsubstitutable_essentials.append(missing)

    can_prepare = len(unsubstitutable_essentials) == 0

    if not can_prepare:
        names = ", ".join(item["name"] for item in unsubstitutable_essentials)
        feasibility_message = (
            f"Cannot prepare {recipe['title']} authentically as-is because essential core "
            f"ingredient(s) are unavailable and have no safe 1:1 substitute: {names}. "
            "Please add them to your shopping list or choose a different recipe."
        )
    elif suggested_substitutions or skipped_optionals:
        feasibility_message = (
            f"{recipe['title']} can still be prepared with smart adaptations using your available ingredients."
        )
    else:
        feasibility_message = f"All essential ingredients are available to prepare {recipe['title']}!"

    # Adapt cooking instructions accurately
    sub_map = {s["missing_ingredient"].lower(): s for s in suggested_substitutions}
    opt_names = [o["name"].lower() for o in skipped_optionals]
    adjusted_instructions: list[str] = []

    for step in recipe["instructions"]:
        updated = step
        step_lower = step.lower()
        notes: list[str] = []

        for m_name, sub_info in sub_map.items():
            if m_name in step_lower:
                notes.append(f"Substitution: use {sub_info['substitute']} instead of {sub_info['missing_ingredient']}")
        for opt_name in opt_names:
            if opt_name in step_lower:
                notes.append(f"Optional '{opt_name}' skipped")

        if notes:
            updated = f"{updated} ({'; '.join(notes)}.)"
        adjusted_instructions.append(updated)

    if skipped_optionals and not any("skipped" in s.lower() for s in adjusted_instructions):
        skipped_list_str = ", ".join(o["name"] for o in skipped_optionals)
        adjusted_instructions.append(
            f"Adaptation Note: Optional ingredient(s) omitted ({skipped_list_str}) — dish flavor remains balanced without them."
        )

    final_required_ingredients = list(comparison["available_ingredients"])
    for sub in suggested_substitutions:
        final_required_ingredients.append(
            {
                "name": f"{sub['substitute']} (replaces {sub['missing_ingredient']})",
                "quantity": sub["quantity"],
                "is_essential": True,
                "is_substituted": True,
            }
        )

    return {
        "recipe_id": recipe["id"],
        "recipe_title": recipe["title"],
        "can_prepare": can_prepare,
        "feasibility_message": feasibility_message,
        "available_ingredients": comparison["available_ingredients"],
        "required_additional_ingredients": unsubstitutable_essentials,
        "suggested_substitutions": suggested_substitutions,
        "skipped_optional_ingredients": skipped_optionals,
        "final_required_ingredients": final_required_ingredients,
        "adjusted_instructions": adjusted_instructions,
    }
