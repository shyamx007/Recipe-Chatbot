"""REST API routes for RecipeBot AI."""

import json
import threading
import time
from collections import defaultdict, deque
from typing import Any, Callable

from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError

from ai_engine import (
    AIServiceError,
    chat_with_assistant,
    generate_ai_recipe,
    is_gemini_configured,
)
from config import Config
from database import db_session, ensure_default_user, serialize_recipe_row, serialize_recipe_rows
from models.schemas import (
    AIRecipeRequest,
    AIRecipeResponse,
    ChatRequest,
    CookingProgressUpdateRequest,
    FavoriteRequest,
    IngredientCompareRequest,
    RatingRequest,
    RecipeAdaptRequest,
    ShoppingItemRequest,
    ShoppingItemUpdateRequest,
    SuggestRequest,
    UserProfileUpdateRequest,
)
from recipe_engine import (
    _violates_allergies,
    _violates_diet,
    adapt_recipe_with_available,
    compare_recipe_ingredients,
    suggest_recipes,
)
from services.image_resolver import resolve_recipe_image
from services.normalizer import normalize_ingredient

api_bp = Blueprint("api", __name__, url_prefix="/api")

# Thread-safe in-memory sliding-window rate limiter per IP for AI endpoints
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = threading.Lock()


def _client_ip() -> str:
    """Resolve client IP cleanly behind Render/reverse proxies."""
    fwd = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return fwd or request.remote_addr or "local"


def _check_rate_limit(bucket_key: str) -> tuple[bool, int]:
    """Enforce per-minute request limits on AI endpoints safely across threads."""
    limit = Config.AI_RATE_LIMIT_PER_MINUTE
    now = time.time()
    with _rate_lock:
        window = _rate_buckets[bucket_key]
        while window and now - window[0] > 60.0:
            window.popleft()
        if len(window) >= limit:
            retry_after = max(1, int(60 - (now - window[0])))
            return False, retry_after
        window.append(now)
        # Prevent unbounded bucket map growth over long uptimes
        if len(_rate_buckets) > 2000:
            stale_keys = [
                k for k, dq in _rate_buckets.items() if not dq or now - dq[-1] > 60.0
            ]
            for k in stale_keys:
                del _rate_buckets[k]
    return True, 0


def _get_db_path() -> str:
    return current_app.config.get("DATABASE_PATH", Config.DATABASE_PATH)


def _validation_error_response(exc: ValidationError):
    errors = [
        {"field": ".".join(str(x) for x in err["loc"]), "message": err["msg"]}
        for err in exc.errors()
    ]
    return jsonify({"error": "Validation failed", "details": errors}), 400


@api_bp.get("/health")
def health_check():
    """Return service health, recipe count, and Gemini configuration status."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        recipe_count = conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
        ingredient_count = conn.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0]
    ai_valid, ai_code, _ai_msg = Config.inspect_gemini_key()
    return jsonify(
        {
            "status": "ok",
            "service": "RecipeBot AI API",
            "database": "connected",
            "recipes_count": recipe_count,
            "ingredients_count": ingredient_count,
            "ai_configured": ai_valid,
            "ai_status": ai_code,
            "ai_model": Config.GEMINI_MODEL if ai_valid else None,
        }
    ), 200


@api_bp.get("/ingredients")
def list_ingredients():
    """List available ingredients, prioritizing common Indian staples."""
    search = request.args.get("search", "").strip().lower()
    only_indian = request.args.get("indian", "").lower() in ("1", "true")
    db_path = _get_db_path()

    with db_session(db_path) as conn:
        sql = "SELECT id, name, normalized_name, category, is_common_indian FROM ingredients WHERE 1=1"
        params: list[Any] = []
        if only_indian:
            sql += " AND is_common_indian = 1"
        if search:
            sql += " AND (LOWER(name) LIKE ? OR LOWER(normalized_name) LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        sql += " ORDER BY is_common_indian DESC, name ASC"
        rows = conn.execute(sql, params).fetchall()

    return jsonify(
        {
            "ingredients": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "normalized_name": r["normalized_name"],
                    "category": r["category"],
                    "is_common_indian": bool(r["is_common_indian"]),
                }
                for r in rows
            ]
        }
    ), 200


@api_bp.get("/recipes")
def list_recipes():
    """Browse or filter recipes in the SQLite database."""
    search = request.args.get("search", "").strip().lower()
    cuisine = request.args.get("cuisine", "all").strip()
    dietary = request.args.get("dietary", "all").strip().lower()
    allergies_raw = request.args.get("allergies", "").strip()
    allergies = [a.strip() for a in allergies_raw.split(",") if a.strip()] if allergies_raw else []
    popular_only = request.args.get("popular", "").lower() in ("1", "true")
    max_time_raw = request.args.get("max_time", "").strip()
    limit_raw = request.args.get("limit", "60").strip()

    max_time = None
    if max_time_raw:
        try:
            max_time = int(max_time_raw)
            if max_time <= 0:
                return jsonify({"error": "max_time must be positive"}), 400
        except ValueError:
            return jsonify({"error": "max_time must be an integer"}), 400

    try:
        limit = max(1, min(100, int(limit_raw)))
    except ValueError:
        return jsonify({"error": "limit must be an integer"}), 400

    db_path = _get_db_path()
    with db_session(db_path) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY is_popular DESC, id ASC").fetchall()
        serialized = serialize_recipe_rows(conn, rows)
        recipes: list[dict[str, Any]] = []
        for recipe in serialized:
            if popular_only and not recipe["is_popular"]:
                continue
            if cuisine.lower() != "all" and recipe["cuisine"].lower() != cuisine.lower():
                continue
            if max_time is not None and recipe["total_time_minutes"] > max_time:
                continue
            if _violates_diet(recipe, dietary):
                continue
            if _violates_allergies(recipe, allergies):
                continue
            if search:
                haystack = " ".join(
                    [
                        recipe["title"].lower(),
                        recipe["description"].lower(),
                        recipe["cuisine"].lower(),
                        " ".join(i["name"].lower() for i in recipe["ingredients"]),
                    ]
                )
                if search not in haystack:
                    continue
            recipes.append(recipe)
            if len(recipes) >= limit:
                break

    return jsonify({"recipes": recipes, "total": len(recipes)}), 200


@api_bp.get("/recipes/<int:recipe_id>")
def get_recipe_detail(recipe_id: int):
    """Fetch full recipe details and record it in recently_viewed."""
    track_view = request.args.get("track_view", "1") != "0"
    db_path = _get_db_path()

    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not row:
            return jsonify({"error": f"Recipe {recipe_id} not found"}), 404

        if track_view:
            conn.execute(
                """
                INSERT INTO recently_viewed (user_id, recipe_id, viewed_at)
                VALUES (1, ?, datetime('now'))
                ON CONFLICT(user_id, recipe_id) DO UPDATE SET viewed_at = datetime('now')
                """,
                (recipe_id,),
            )

        recipe = serialize_recipe_row(conn, row)
    return jsonify({"recipe": recipe}), 200


@api_bp.post("/recipes/save-ai")
def save_ai_recipe():
    """Persist a validated AI-generated recipe into SQLite so it can be favorited or viewed offline."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON body"}), 400

    try:
        validated = AIRecipeResponse.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    data = validated.model_dump()
    db_path = _get_db_path()

    with db_session(db_path) as conn:
        existing = conn.execute(
            "SELECT * FROM recipes WHERE LOWER(title) = LOWER(?)", (data["title"].strip(),)
        ).fetchone()
        if existing:
            return jsonify({"recipe": serialize_recipe_row(conn, existing)}), 200

        resolved_image_url = data.get("image_url")
        if not resolved_image_url:
            resolved_image_url = resolve_recipe_image(
                title=data["title"],
                cuisine=data.get("cuisine", ""),
                ingredients=[item["name"] for item in data.get("ingredients", [])],
                allow_remote=True,
            )["image_url"]

        cursor = conn.execute(
            """
            INSERT INTO recipes (
                title, description, image_url, cuisine, dietary_category,
                is_gluten_free, prep_time_minutes, cook_time_minutes,
                total_time_minutes, difficulty, servings, instructions_json,
                cooking_tips_json, allergens_json, calories, is_popular, is_ai_generated
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1)
            """,
            (
                data["title"],
                data["description"],
                resolved_image_url,
                data["cuisine"],
                data["dietary_category"],
                0,
                data["prep_time_minutes"],
                data["cook_time_minutes"],
                data["prep_time_minutes"] + data["cook_time_minutes"],
                data["difficulty"],
                data["servings"],
                json.dumps(data["instructions"]),
                json.dumps(data["cooking_tips"]),
                json.dumps([]),
                350,
            ),
        )
        recipe_id = cursor.lastrowid

        for item in data["ingredients"]:
            norm = normalize_ingredient(item["name"])
            if not norm:
                continue
            ing_row = conn.execute(
                "SELECT id FROM ingredients WHERE normalized_name = ?", (norm,)
            ).fetchone()
            if ing_row:
                ing_id = ing_row["id"]
            else:
                ing_cursor = conn.execute(
                    "INSERT INTO ingredients (name, normalized_name, category) VALUES (?, ?, 'Pantry')",
                    (item["name"], norm),
                )
                ing_id = ing_cursor.lastrowid

            conn.execute(
                """
                INSERT OR IGNORE INTO recipe_ingredients (recipe_id, ingredient_id, quantity, is_optional)
                VALUES (?, ?, ?, 0)
                """,
                (recipe_id, ing_id, item["quantity"]),
            )

        saved_row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        recipe = serialize_recipe_row(conn, saved_row)

    return jsonify({"recipe": recipe, "message": "AI recipe saved to local library"}), 201


@api_bp.post("/recipes/<int:recipe_id>/rating")
def rate_recipe(recipe_id: int):
    """Save or update a 1-5 star rating and optional review for a recipe."""
    payload = request.get_json(silent=True) or {}
    try:
        req = RatingRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_path = _get_db_path()
    with db_session(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not exists:
            return jsonify({"error": f"Recipe {recipe_id} not found"}), 404

        conn.execute(
            """
            INSERT INTO recipe_ratings (user_id, recipe_id, rating, review, created_at)
            VALUES (1, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id, recipe_id) DO UPDATE SET
                rating = excluded.rating,
                review = excluded.review,
                created_at = datetime('now')
            """,
            (recipe_id, req.rating, req.review.strip()),
        )
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        recipe = serialize_recipe_row(conn, row)

    return jsonify({"recipe": recipe, "message": "Rating saved"}), 200


@api_bp.get("/recently-viewed")
def get_recently_viewed():
    """Fetch the user's most recently viewed recipes."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT r.*
            FROM recently_viewed rv
            JOIN recipes r ON r.id = rv.recipe_id
            WHERE rv.user_id = 1
            ORDER BY rv.viewed_at DESC
            LIMIT 12
            """
        ).fetchall()
        recipes = serialize_recipe_rows(conn, rows)
    return jsonify({"recipes": recipes}), 200


@api_bp.post("/suggest")
def suggest_recipes_endpoint():
    """Recommend and rank database recipes by ingredient match and dietary safety."""
    payload = request.get_json(silent=True) or {}
    try:
        req = SuggestRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_path = _get_db_path()
    suggestions = suggest_recipes(
        ingredients=req.ingredients,
        dietary_preference=req.dietary_preference,
        allergies=req.allergies,
        cuisine=req.cuisine,
        max_prep_time=req.max_prep_time,
        search_query=req.search_query,
        limit=req.limit,
        db_path=db_path,
    )

    return jsonify(
        {
            "recipes": suggestions,
            "count": len(suggestions),
            "source": "database",
        }
    ), 200


@api_bp.post("/ai-recipe")
def ai_recipe_endpoint():
    """Generate a validated custom recipe via Google Gemini API."""
    payload = request.get_json(silent=True) or {}
    try:
        req = AIRecipeRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    allowed, retry_after = _check_rate_limit(f"ai:{_client_ip()}")
    if not allowed:
        return jsonify(
            {
                "error": f"Rate limit exceeded. Please wait {retry_after} seconds before requesting another AI recipe.",
                "code": "RATE_LIMIT_EXCEEDED",
            }
        ), 429

    try:
        recipe = generate_ai_recipe(req)
        return jsonify({"recipe": recipe, "source": "gemini"}), 200
    except AIServiceError as exc:
        return jsonify({"error": exc.message, "code": exc.code}), exc.status_code


@api_bp.post("/chat")
def ai_chat_endpoint():
    """Interactive context-aware cooking chatbot powered by Google Gemini."""
    payload = request.get_json(silent=True) or {}
    try:
        req = ChatRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    allowed, retry_after = _check_rate_limit(f"chat:{_client_ip()}")
    if not allowed:
        return jsonify(
            {
                "error": f"Rate limit exceeded. Please wait {retry_after} seconds.",
                "code": "RATE_LIMIT_EXCEEDED",
            }
        ), 429

    try:
        result = chat_with_assistant(req)
        return jsonify(result), 200
    except AIServiceError as exc:
        return jsonify({"error": exc.message, "code": exc.code}), exc.status_code


@api_bp.get("/favorites")
def get_favorites():
    """Return all favorite recipes saved in SQLite."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT r.*, f.id AS favorite_id, f.created_at AS favorited_at
            FROM favorites f
            JOIN recipes r ON r.id = f.recipe_id
            WHERE f.user_id = 1
            ORDER BY f.created_at DESC
            """
        ).fetchall()
        serialized = serialize_recipe_rows(conn, rows)
        favorites = []
        for item, row in zip(serialized, rows):
            item["favorite_id"] = row["favorite_id"]
            item["favorited_at"] = row["favorited_at"]
            favorites.append(item)

    return jsonify({"favorites": favorites, "count": len(favorites)}), 200


@api_bp.post("/favorites")
def add_favorite():
    """Save a recipe to favorites."""
    payload = request.get_json(silent=True) or {}
    try:
        req = FavoriteRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_path = _get_db_path()
    with db_session(db_path) as conn:
        recipe_row = conn.execute("SELECT * FROM recipes WHERE id = ?", (req.recipe_id,)).fetchone()
        if not recipe_row:
            return jsonify({"error": f"Recipe {req.recipe_id} not found"}), 404

        conn.execute(
            "INSERT OR IGNORE INTO favorites (user_id, recipe_id) VALUES (1, ?)",
            (req.recipe_id,),
        )
        fav = conn.execute(
            "SELECT id FROM favorites WHERE user_id = 1 AND recipe_id = ?",
            (req.recipe_id,),
        ).fetchone()
        recipe = serialize_recipe_row(conn, recipe_row)

    return jsonify(
        {
            "message": "Added to favorites",
            "favorite_id": fav["id"],
            "recipe": recipe,
        }
    ), 201


@api_bp.delete("/favorites/<int:item_id>")
def remove_favorite(item_id: int):
    """Remove a favorite by recipe_id or favorite record id."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM favorites WHERE user_id = 1 AND (recipe_id = ? OR id = ?)",
            (item_id, item_id),
        )
        if cur.rowcount == 0:
            return jsonify({"error": f"Favorite for id {item_id} not found"}), 404

    return jsonify({"message": "Removed from favorites", "removed_id": item_id}), 200


@api_bp.get("/shopping-list")
def get_shopping_list():
    """List all shopping list items ordered by purchase status and creation time."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT sl.*, r.title AS recipe_title, r.image_url AS recipe_image_url
            FROM shopping_list sl
            LEFT JOIN recipes r ON r.id = sl.recipe_id
            WHERE sl.user_id = 1
            ORDER BY sl.is_purchased ASC, sl.created_at DESC
            """
        ).fetchall()
        items = [
            {
                "id": r["id"],
                "ingredient_name": r["ingredient_name"],
                "normalized_name": r["normalized_name"],
                "quantity": r["quantity"],
                "category": r["category"],
                "recipe_id": r["recipe_id"],
                "recipe_title": r["recipe_title"],
                "recipe_image_url": r["recipe_image_url"],
                "is_purchased": bool(r["is_purchased"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    return jsonify({"items": items, "count": len(items)}), 200


@api_bp.post("/shopping-list")
def add_shopping_items():
    """Add one item or a batch of missing ingredients to the shopping list."""
    payload = request.get_json(silent=True) or {}
    try:
        req = ShoppingItemRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    raw_items: list[dict[str, Any]] = []
    if req.items:
        raw_items = req.items
    elif req.ingredient_name:
        raw_items = [
            {
                "ingredient_name": req.ingredient_name,
                "quantity": req.quantity,
                "category": req.category,
                "recipe_id": req.recipe_id,
            }
        ]
    else:
        return jsonify({"error": "Provide ingredient_name or items list"}), 400

    db_path = _get_db_path()
    added_count = 0
    with db_session(db_path) as conn:
        for entry in raw_items:
            name = str(entry.get("ingredient_name") or entry.get("name") or "").strip()
            if not name:
                continue
            norm = normalize_ingredient(name) or name.lower()
            qty = str(entry.get("quantity") or "").strip()
            cat = str(entry.get("category") or "Groceries").strip()
            rec_id = entry.get("recipe_id", req.recipe_id)
            if rec_id is not None:
                valid_rec = conn.execute("SELECT 1 FROM recipes WHERE id = ?", (rec_id,)).fetchone()
                if not valid_rec:
                    rec_id = None

            conn.execute(
                """
                INSERT INTO shopping_list (user_id, list_id, ingredient_name, normalized_name, quantity, category, recipe_id, is_purchased)
                VALUES (1, 1, ?, ?, ?, ?, ?, 0)
                ON CONFLICT(user_id, normalized_name) DO UPDATE SET
                    quantity = CASE WHEN excluded.quantity != '' THEN excluded.quantity ELSE shopping_list.quantity END,
                    recipe_id = COALESCE(excluded.recipe_id, shopping_list.recipe_id),
                    is_purchased = 0
                """,
                (name, norm, qty, cat, rec_id),
            )
            added_count += 1

        rows = conn.execute(
            """
            SELECT sl.*, r.title AS recipe_title, r.image_url AS recipe_image_url
            FROM shopping_list sl
            LEFT JOIN recipes r ON r.id = sl.recipe_id
            WHERE sl.user_id = 1
            ORDER BY sl.is_purchased ASC, sl.created_at DESC
            """
        ).fetchall()
        items = [
            {
                "id": r["id"],
                "ingredient_name": r["ingredient_name"],
                "normalized_name": r["normalized_name"],
                "quantity": r["quantity"],
                "category": r["category"],
                "recipe_id": r["recipe_id"],
                "recipe_title": r["recipe_title"],
                "recipe_image_url": r["recipe_image_url"],
                "is_purchased": bool(r["is_purchased"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    return jsonify({"message": f"Added {added_count} item(s) to shopping list", "items": items}), 201


@api_bp.patch("/shopping-list/<int:item_id>")
def update_shopping_item(item_id: int):
    """Toggle purchased state or update quantity of a shopping list item."""
    payload = request.get_json(silent=True) or {}
    try:
        req = ShoppingItemUpdateRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_path = _get_db_path()
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM shopping_list WHERE id = ? AND user_id = 1", (item_id,)
        ).fetchone()
        if not row:
            return jsonify({"error": f"Shopping list item {item_id} not found"}), 404

        new_purchased = int(req.is_purchased) if req.is_purchased is not None else row["is_purchased"]
        new_quantity = req.quantity if req.quantity is not None else row["quantity"]

        conn.execute(
            "UPDATE shopping_list SET is_purchased = ?, quantity = ? WHERE id = ?",
            (new_purchased, new_quantity, item_id),
        )
        updated = conn.execute("SELECT * FROM shopping_list WHERE id = ?", (item_id,)).fetchone()

    return jsonify(
        {
            "item": {
                "id": updated["id"],
                "ingredient_name": updated["ingredient_name"],
                "normalized_name": updated["normalized_name"],
                "quantity": updated["quantity"],
                "category": updated["category"],
                "recipe_id": updated["recipe_id"],
                "is_purchased": bool(updated["is_purchased"]),
                "created_at": updated["created_at"],
            }
        }
    ), 200


@api_bp.delete("/shopping-list/<int:item_id>")
def delete_shopping_item(item_id: int):
    """Delete an item from the shopping list."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM shopping_list WHERE id = ? AND user_id = 1", (item_id,)
        )
        if cur.rowcount == 0:
            return jsonify({"error": f"Shopping list item {item_id} not found"}), 404
    return jsonify({"message": "Item removed", "id": item_id}), 200


@api_bp.get("/profile")
def get_profile():
    """Fetch user dietary preferences, allergies, and theme settings."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        row = ensure_default_user(conn)
    return jsonify(
        {
            "profile": {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "dietary_preference": row["dietary_preference"],
                "allergies": json.loads(row["allergies_json"]),
                "preferred_cuisines": json.loads(row["preferred_cuisines_json"]),
                "dark_mode": bool(row["dark_mode"]),
            }
        }
    ), 200


@api_bp.put("/profile")
def update_profile():
    """Update user dietary preferences, allergies, or theme mode."""
    payload = request.get_json(silent=True) or {}
    try:
        req = UserProfileUpdateRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_path = _get_db_path()
    with db_session(db_path) as conn:
        row = ensure_default_user(conn)
        name = req.name.strip() if req.name is not None else row["name"]
        diet = req.dietary_preference if req.dietary_preference is not None else row["dietary_preference"]
        allergies = (
            json.dumps([a.strip().lower() for a in req.allergies if a.strip()])
            if req.allergies is not None
            else row["allergies_json"]
        )
        cuisines = (
            json.dumps(req.preferred_cuisines)
            if req.preferred_cuisines is not None
            else row["preferred_cuisines_json"]
        )
        dark_mode = int(req.dark_mode) if req.dark_mode is not None else row["dark_mode"]

        conn.execute(
            """
            UPDATE users
            SET name = ?, dietary_preference = ?, allergies_json = ?,
                preferred_cuisines_json = ?, dark_mode = ?, updated_at = datetime('now')
            WHERE id = 1
            """,
            (name, diet, allergies, cuisines, dark_mode),
        )
        updated = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()

    return jsonify(
        {
            "profile": {
                "id": updated["id"],
                "name": updated["name"],
                "email": updated["email"],
                "dietary_preference": updated["dietary_preference"],
                "allergies": json.loads(updated["allergies_json"]),
                "preferred_cuisines": json.loads(updated["preferred_cuisines_json"]),
                "dark_mode": bool(updated["dark_mode"]),
            },
            "message": "Profile updated",
        }
    ), 200


@api_bp.post("/recipes/<int:recipe_id>/compare")
def compare_ingredients_endpoint(recipe_id: int):
    """Compare recipe ingredients against user's available kitchen ingredients."""
    payload = request.get_json(silent=True) or {}
    try:
        req = IngredientCompareRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    result = compare_recipe_ingredients(
        recipe_id=recipe_id,
        available_ingredients=req.available_ingredients,
        db_path=_get_db_path(),
    )
    if result is None:
        return jsonify({"error": f"Recipe {recipe_id} not found"}), 404
    return jsonify(result), 200


@api_bp.post("/recipes/<int:recipe_id>/adapt")
def adapt_recipe_endpoint(recipe_id: int):
    """Adapt a recipe when the user skips buying missing ingredients."""
    payload = request.get_json(silent=True) or {}
    try:
        req = RecipeAdaptRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    adapted = adapt_recipe_with_available(
        recipe_id=recipe_id,
        available_ingredients=req.available_ingredients,
        db_path=_get_db_path(),
    )
    if adapted is None:
        return jsonify({"error": f"Recipe {recipe_id} not found"}), 404
    return jsonify(adapted), 200


@api_bp.get("/search-history")
def get_search_history():
    """Return recent ingredient/recipe searches."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, query, ingredients_json, dietary_filter, cuisine_filter, result_count, created_at
            FROM search_history
            WHERE user_id = 1
            ORDER BY created_at DESC, id DESC
            LIMIT 15
            """
        ).fetchall()
    return jsonify(
        {
            "history": [
                {
                    "id": r["id"],
                    "query": r["query"],
                    "ingredients": json.loads(r["ingredients_json"]),
                    "dietary_filter": r["dietary_filter"],
                    "cuisine_filter": r["cuisine_filter"],
                    "result_count": r["result_count"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
        }
    ), 200


@api_bp.get("/cooking-progress/<int:recipe_id>")
def get_cooking_progress(recipe_id: int):
    """Retrieve persisted guided cooking progress for a recipe."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        recipe_exists = conn.execute("SELECT 1 FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not recipe_exists:
            return jsonify({"error": f"Recipe {recipe_id} not found"}), 404
        row = conn.execute(
            "SELECT * FROM cooking_progress WHERE user_id = 1 AND recipe_id = ?",
            (recipe_id,),
        ).fetchone()

    if not row:
        return jsonify(
            {
                "progress": {
                    "recipe_id": recipe_id,
                    "current_step": 0,
                    "completed_steps": [],
                    "is_completed": False,
                    "updated_at": None,
                }
            }
        ), 200

    return jsonify(
        {
            "progress": {
                "recipe_id": recipe_id,
                "current_step": row["current_step"],
                "completed_steps": json.loads(row["completed_steps_json"]),
                "is_completed": bool(row["is_completed"]),
                "updated_at": row["updated_at"],
            }
        }
    ), 200


@api_bp.put("/cooking-progress/<int:recipe_id>")
def upsert_cooking_progress(recipe_id: int):
    """Save or update step-by-step guided cooking progress in SQLite."""
    payload = request.get_json(silent=True) or {}
    try:
        req = CookingProgressUpdateRequest.model_validate(payload)
    except ValidationError as exc:
        return _validation_error_response(exc)

    db_path = _get_db_path()
    with db_session(db_path) as conn:
        recipe_exists = conn.execute("SELECT 1 FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not recipe_exists:
            return jsonify({"error": f"Recipe {recipe_id} not found"}), 404

        unique_completed = sorted(set(s for s in req.completed_steps if s >= 0))
        conn.execute(
            """
            INSERT INTO cooking_progress (user_id, recipe_id, current_step, completed_steps_json, is_completed, updated_at)
            VALUES (1, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id, recipe_id) DO UPDATE SET
                current_step = excluded.current_step,
                completed_steps_json = excluded.completed_steps_json,
                is_completed = excluded.is_completed,
                updated_at = datetime('now')
            """,
            (recipe_id, req.current_step, json.dumps(unique_completed), int(req.is_completed)),
        )
        updated = conn.execute(
            "SELECT * FROM cooking_progress WHERE user_id = 1 AND recipe_id = ?",
            (recipe_id,),
        ).fetchone()

    return jsonify(
        {
            "progress": {
                "recipe_id": recipe_id,
                "current_step": updated["current_step"],
                "completed_steps": json.loads(updated["completed_steps_json"]),
                "is_completed": bool(updated["is_completed"]),
                "updated_at": updated["updated_at"],
            }
        }
    ), 200


@api_bp.post("/cooking-progress/<int:recipe_id>/complete")
def complete_cooking_progress(recipe_id: int):
    """Mark a guided cooking session as completed in SQLite."""
    db_path = _get_db_path()
    with db_session(db_path) as conn:
        row = conn.execute("SELECT instructions_json FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if not row:
            return jsonify({"error": f"Recipe {recipe_id} not found"}), 404
        steps = json.loads(row["instructions_json"])
        all_indices = list(range(len(steps)))
        last_step = max(0, len(steps) - 1)
        conn.execute(
            """
            INSERT INTO cooking_progress (user_id, recipe_id, current_step, completed_steps_json, is_completed, updated_at)
            VALUES (1, ?, ?, ?, 1, datetime('now'))
            ON CONFLICT(user_id, recipe_id) DO UPDATE SET
                current_step = excluded.current_step,
                completed_steps_json = excluded.completed_steps_json,
                is_completed = 1,
                updated_at = datetime('now')
            """,
            (recipe_id, last_step, json.dumps(all_indices)),
        )
        updated = conn.execute(
            "SELECT * FROM cooking_progress WHERE user_id = 1 AND recipe_id = ?",
            (recipe_id,),
        ).fetchone()

    return jsonify(
        {
            "progress": {
                "recipe_id": recipe_id,
                "current_step": updated["current_step"],
                "completed_steps": json.loads(updated["completed_steps_json"]),
                "is_completed": bool(updated["is_completed"]),
                "updated_at": updated["updated_at"],
            },
            "message": "Cooking session completed",
        }
    ), 200
