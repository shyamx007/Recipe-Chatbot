"""Comprehensive pytest suite for RecipeBot AI backend API and engines."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai_engine import AIServiceError, validate_ai_recipe_payload
from app import create_app


@pytest.fixture()
def client(tmp_path):
    """Create an isolated test client backed by a temporary SQLite database."""
    from routes.api import _rate_buckets

    _rate_buckets.clear()
    db_file = str(tmp_path / "test_recipebot.db")
    app = create_app(db_path=db_file)
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_and_seeded_count(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["recipes_count"] >= 50
    assert data["ingredients_count"] >= 30


def test_list_and_filter_recipes(client):
    res = client.get("/api/recipes?cuisine=South%20Indian")
    assert res.status_code == 200
    data = res.get_json()
    assert len(data["recipes"]) >= 10
    assert all(r["cuisine"] == "South Indian" for r in data["recipes"])

    veg_res = client.get("/api/recipes?dietary=vegan")
    assert veg_res.status_code == 200
    assert all(r["dietary_category"] == "vegan" for r in veg_res.get_json()["recipes"])


def test_recipe_detail_and_recently_viewed(client):
    detail_res = client.get("/api/recipes/1")
    assert detail_res.status_code == 200
    recipe = detail_res.get_json()["recipe"]
    assert recipe["id"] == 1
    assert len(recipe["instructions"]) >= 3

    recent_res = client.get("/api/recently-viewed")
    assert recent_res.status_code == 200
    recent_ids = [r["id"] for r in recent_res.get_json()["recipes"]]
    assert 1 in recent_ids


def test_ingredient_matching_and_ranking(client):
    res = client.post(
        "/api/suggest",
        json={
            "ingredients": ["Potato", "Onion", "Green Chilli", "Rice", "Spices", "Curry Leaves"],
            "dietary_preference": "all",
            "cuisine": "South Indian",
        },
    )
    assert res.status_code == 200
    recipes = res.get_json()["recipes"]
    assert len(recipes) >= 1
    # Ensure descending ranking by match_percentage
    percentages = [r["match_percentage"] for r in recipes]
    assert percentages == sorted(percentages, reverse=True)
    first = recipes[0]
    assert "available_ingredients" in first
    assert "missing_ingredients" in first


def test_dietary_and_allergy_exclusion(client):
    # Vegetarian filter must never return chicken/fish/egg recipes
    veg_res = client.post(
        "/api/suggest",
        json={
            "ingredients": ["Chicken", "Egg", "Fish", "Onion", "Tomato", "Rice", "Spices"],
            "dietary_preference": "vegetarian",
        },
    )
    assert veg_res.status_code == 200
    for r in veg_res.get_json()["recipes"]:
        assert r["dietary_category"] in ("vegetarian", "vegan")

    # Dairy allergy must exclude Paneer Butter Masala / Curd Rice / Butter Chicken
    dairy_res = client.post(
        "/api/suggest",
        json={
            "ingredients": ["Paneer", "Tomato", "Onion", "Rice", "Curd"],
            "allergies": ["dairy"],
        },
    )
    assert dairy_res.status_code == 200
    for r in dairy_res.get_json()["recipes"]:
        assert "dairy" not in [a.lower() for a in r["allergens"]]
        ing_norms = [i["normalized_name"] for i in r["ingredients"]]
        assert "paneer" not in ing_norms
        assert "curd" not in ing_norms


def test_favorites_persistence(client):
    add_res = client.post("/api/favorites", json={"recipe_id": 1})
    assert add_res.status_code == 201

    list_res = client.get("/api/favorites")
    assert list_res.status_code == 200
    assert any(r["id"] == 1 for r in list_res.get_json()["favorites"])

    del_res = client.delete("/api/favorites/1")
    assert del_res.status_code == 200

    list_after = client.get("/api/favorites")
    assert all(r["id"] != 1 for r in list_after.get_json()["favorites"])


def test_shopping_list_persistence(client):
    post_res = client.post(
        "/api/shopping-list",
        json={
            "items": [
                {"ingredient_name": "Paneer", "quantity": "250g", "category": "Dairy", "recipe_id": 1},
                {"ingredient_name": "Tomato", "quantity": "4 pcs", "category": "Vegetables"},
            ]
        },
    )
    assert post_res.status_code == 201
    items = post_res.get_json()["items"]
    assert len(items) == 2

    item_id = items[0]["id"]
    patch_res = client.patch(f"/api/shopping-list/{item_id}", json={"is_purchased": True})
    assert patch_res.status_code == 200
    assert patch_res.get_json()["item"]["is_purchased"] is True

    del_res = client.delete(f"/api/shopping-list/{item_id}")
    assert del_res.status_code == 200

    get_res = client.get("/api/shopping-list")
    assert len(get_res.get_json()["items"]) == 1


def test_rating_and_profile_endpoints(client):
    rate_res = client.post("/api/recipes/1/rating", json={"rating": 5, "review": "Crispy and delicious!"})
    assert rate_res.status_code == 200
    assert rate_res.get_json()["recipe"]["average_rating"] == 5.0

    prof_res = client.put(
        "/api/profile",
        json={"name": "Aarav", "dietary_preference": "vegetarian", "allergies": ["nuts"], "dark_mode": True},
    )
    assert prof_res.status_code == 200
    profile = prof_res.get_json()["profile"]
    assert profile["name"] == "Aarav"
    assert profile["dietary_preference"] == "vegetarian"
    assert profile["dark_mode"] is True


def test_ai_endpoints_fail_safely_without_key(client, monkeypatch):
    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "")
    ai_res = client.post("/api/ai-recipe", json={"ingredients": ["Potato", "Onion"]})
    assert ai_res.status_code == 503
    assert ai_res.get_json()["code"] == "AI_NOT_CONFIGURED"

    chat_res = client.post("/api/chat", json={"message": "What can I cook with potatoes?"})
    assert chat_res.status_code == 503
    assert chat_res.get_json()["code"] == "AI_NOT_CONFIGURED"


def test_ai_json_validation_rejects_invalid_payload():
    with pytest.raises(AIServiceError):
        validate_ai_recipe_payload({"title": "Bad"})

    valid = validate_ai_recipe_payload(
        {
            "title": "Spiced Aloo Jeera",
            "description": "Quick cumin-tempered baby potatoes with green chillies and coriander.",
            "cuisine": "North Indian",
            "dietary_category": "vegan",
            "prep_time_minutes": 10,
            "cook_time_minutes": 15,
            "difficulty": "Easy",
            "servings": 2,
            "ingredients": [
                {"name": "Potato", "quantity": "3 medium", "available": True},
                {"name": "Cumin Seeds", "quantity": "1 tsp", "available": True},
            ],
            "missing_ingredients": [],
            "instructions": [
                "Boil and cube potatoes.",
                "Saute cumin in oil and toss potatoes with spices for 5 minutes.",
            ],
            "cooking_tips": ["Serve warm with chapati."],
            "substitutions": ["Use ghee instead of oil if not vegan."],
        }
    )
    assert valid["total_time_minutes"] == 25
    assert valid["is_ai_generated"] is True


def test_ingredient_comparison_and_optional_classification(client):
    # Recipe 3 is South Indian Lemon Rice which has optional Peanuts
    detail = client.get("/api/recipes/3").get_json()["recipe"]
    assert detail["title"] == "South Indian Lemon Rice"

    comp = client.post(
        "/api/recipes/3/compare",
        json={"available_ingredients": ["Rice", "Lemon", "Green Chilli", "Ginger", "Curry Leaves", "Mustard Seeds", "Chana Dal", "Spices", "Oil"]},
    )
    assert comp.status_code == 200
    data = comp.get_json()
    assert len(data["essential_missing_ingredients"]) == 0
    opt_norms = [o["normalized_name"] for o in data["optional_missing_ingredients"]]
    assert "peanuts" in opt_norms
    # Optional ingredient must never be classified as essential
    ess_norms = [e["normalized_name"] for e in data["essential_missing_ingredients"]]
    assert "peanuts" not in ess_norms


def test_skip_and_adapt_recipe_with_substitutions_and_unsubstitutable_check(client):
    # Case 1: Lemon Rice missing only optional Peanuts and substitutable Oil (has Ghee)
    adapt_ok = client.post(
        "/api/recipes/3/adapt",
        json={"available_ingredients": ["Rice", "Lemon", "Green Chilli", "Ginger", "Curry Leaves", "Mustard Seeds", "Chana Dal", "Spices", "Ghee"]},
    )
    assert adapt_ok.status_code == 200
    ok_data = adapt_ok.get_json()
    assert ok_data["can_prepare"] is True
    assert any(s["missing_ingredient"] == "Oil" for s in ok_data["suggested_substitutions"])
    assert any(s["normalized_name"] == "peanuts" for s in ok_data["skipped_optional_ingredients"])
    assert len(ok_data["adjusted_instructions"]) >= 4

    # Case 2: Chettinad Chicken Curry (id 8) without Chicken must honestly report unsubstitutable essential
    adapt_blocked = client.post(
        "/api/recipes/8/adapt",
        json={"available_ingredients": ["Onion", "Tomato", "Oil"]},
    )
    assert adapt_blocked.status_code == 200
    blocked_data = adapt_blocked.get_json()
    assert blocked_data["can_prepare"] is False
    req_names = [i["normalized_name"] for i in blocked_data["required_additional_ingredients"]]
    assert "chicken" in req_names


def test_shopping_list_deduplication(client):
    # Add duplicate normalized item twice -> should not create duplicate rows
    client.post("/api/shopping-list", json={"ingredient_name": "Tomato", "quantity": "2 pcs"})
    client.post("/api/shopping-list", json={"ingredient_name": "Tomatoes", "quantity": "4 pcs"})
    items = client.get("/api/shopping-list").get_json()["items"]
    assert len(items) == 1
    assert items[0]["quantity"] == "4 pcs"


def test_all_recipes_have_unique_existing_images_and_ai_image_persistence(client):
    from services.image_resolver import resolve_recipe_image

    recipes = client.get("/api/recipes?limit=100").get_json()["recipes"]
    assert len(recipes) >= 55

    image_urls = [r["image_url"] for r in recipes]
    assert all(url and url.startswith("/images/recipes/") for url in image_urls)
    # Every seeded recipe has its own unique image
    assert len(set(image_urls)) == len(recipes)

    public_dir = Path(__file__).resolve().parents[2] / "frontend" / "public"
    for url in image_urls:
        img_file = public_dir / url.lstrip("/")
        assert img_file.exists(), f"Missing recipe image asset: {img_file}"
        assert img_file.stat().st_size > 4000

    # AI recipe image resolver offline match & save-ai persistence
    resolved = resolve_recipe_image("Garlic Egg Fried Rice", cuisine="Chinese", allow_remote=False)
    assert resolved["image_url"].startswith("/images/")

    save_res = client.post(
        "/api/recipes/save-ai",
        json={
            "title": "Garlic Egg Fried Rice",
            "description": "Quick wok-tossed rice with scrambled eggs and toasted garlic.",
            "cuisine": "Chinese",
            "dietary_category": "egg",
            "prep_time_minutes": 10,
            "cook_time_minutes": 10,
            "difficulty": "Easy",
            "servings": 2,
            "ingredients": [
                {"name": "Rice", "quantity": "2 cups", "available": True},
                {"name": "Egg", "quantity": "2 large", "available": True},
            ],
            "instructions": ["Scramble eggs.", "Toss with rice and garlic."],
            "image_url": resolved["image_url"],
        },
    )
    assert save_res.status_code == 201
    saved = save_res.get_json()["recipe"]
    assert saved["image_url"] == resolved["image_url"]

    # Favorite retains image_url
    client.post("/api/favorites", json={"recipe_id": saved["id"]})
    favs = client.get("/api/favorites").get_json()["favorites"]
    fav_match = next(f for f in favs if f["id"] == saved["id"])
    assert fav_match["image_url"] == resolved["image_url"]


def test_non_ascii_api_key_rejected_safely_without_latin1_crash(client, monkeypatch):
    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "# PROJECT: RecipeBot AI \u2013 Invalid Pasted Text")
    res = client.post("/api/chat", json={"message": "How do I prepare dosa?"})
    assert res.status_code == 400
    body = res.get_json()
    assert body["code"] == "AI_KEY_INVALID"
    assert "\u2013" not in body["error"]
    assert "latin-1" not in body["error"]


def test_error_sanitization_never_exposes_gemini_api_key(client, monkeypatch):
    secret = "AIzaSyFakeTestKey1234567890SecretToken"
    monkeypatch.setattr("config.Config.GEMINI_API_KEY", secret)

    class FailingModels:
        def generate_content(self, **_kwargs):
            raise RuntimeError(f"Upstream failure for key={secret}")

    class FailingClient:
        models = FailingModels()

    monkeypatch.setattr("ai_engine._get_client", lambda: FailingClient())
    res = client.post("/api/chat", json={"message": "dosa"})
    assert res.status_code == 502
    err_text = res.get_json()["error"]
    assert secret not in err_text
    assert "[REDACTED]" in err_text


@pytest.mark.parametrize(
    "user_msg,expected_reply",
    [
        ("dosa", "Crispy dosa batter — soak rice & urad dal 5 hours 🥞"),
        ("How do I prepare dosa?", "Heat a tawa, spread batter thinly, drizzle ghee – cook crisp!"),
        ("What can I cook with potatoes and onions?", "Try Aloo Pyaaz Sabzi or Masala Dosa filling."),
        ("How do I make paneer butter masala?", "Simmer paneer in spiced tomato-cashew butter gravy."),
        ("Suggest a healthy breakfast.", "Try Vegetable Rava Upma or Soft Idli with Sambar."),
        ("Explain how to cook rice – step by step.", "1. Rinse rice – 2. Soak 20 min – 3. Simmer 12 min."),
        ("ನಮಸ್ಕಾರ, ದೋಸೆ ಮಾಡುವುದು ಹೇಗೆ?", "ನಮಸ್ಕಾರ! ದೋಸೆ ಮಾಡಲು ಅಕ್ಕಿ ಮತ್ತು ಉದ್ದಿನ ಬೇಳೆಯನ್ನು 5 ಗಂಟೆ ನೆನೆಸಿ."),
        ("नमस्ते, मुझे डोसा बनाना सिखाओ।", "नमस्ते! क्रिस्पी डोसा बनाने के लिए चावल और उड़द दाल भिगोएँ।"),
        ("வணக்கம், தோசை செய்வது எப்படி?", "வணக்கம்! அரிசி மற்றும் உளுந்தை ஊறவைத்து அரைக்கவும்."),
    ],
)
def test_chat_preserves_utf8_english_and_indian_languages(client, monkeypatch, user_msg, expected_reply):
    captured = {}

    class FakeResponse:
        text = expected_reply

    class FakeModels:
        def generate_content(self, **kwargs):
            captured["contents"] = kwargs["contents"]
            captured["model"] = kwargs["model"]
            return FakeResponse()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "AIzaSyDummyValidAsciiKeyForUnitTest123")
    monkeypatch.setattr("ai_engine._get_client", lambda: FakeClient())

    res = client.post("/api/chat", json={"message": user_msg})
    assert res.status_code == 200
    assert "charset=utf-8" in res.content_type.lower()

    # Confirm raw JSON bytes contain unescaped UTF-8 text (not mangled or stripped)
    raw_utf8 = res.data.decode("utf-8")
    assert expected_reply in raw_utf8
    assert res.get_json()["reply"] == expected_reply
    assert captured["contents"][-1].parts[0].text == user_msg


def test_ai_recipe_generation_preserves_utf8_and_image(client, monkeypatch):
    ai_json = json.dumps(
        {
            "title": "South Indian Masala Dosa – Quick Café Style",
            "description": "Crispy rice crêpe with spiced potato masala — ready in 25 mins.",
            "cuisine": "South Indian",
            "dietary_category": "vegan",
            "prep_time_minutes": 10,
            "cook_time_minutes": 15,
            "difficulty": "Easy",
            "servings": 2,
            "ingredients": [
                {"name": "Rice", "quantity": "1 cup", "available": True},
                {"name": "Potato", "quantity": "2 medium", "available": True},
            ],
            "missing_ingredients": [],
            "instructions": [
                "Spread batter on hot tawa – cook until golden.",
                "Add spiced potato filling and fold.",
            ],
            "cooking_tips": ["Serve hot with coconut chutney 🥥"],
            "substitutions": [],
        },
        ensure_ascii=False,
    )

    class FakeRecipeResp:
        text = ai_json

    class FakeModels:
        def generate_content(self, **_kwargs):
            return FakeRecipeResp()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "AIzaSyDummyValidAsciiKeyForUnitTest123")
    monkeypatch.setattr("ai_engine._get_client", lambda: FakeClient())
    monkeypatch.setattr(
        "ai_engine.resolve_recipe_image",
        lambda **_kwargs: {
            "image_url": "/images/recipes/01-classic-masala-dosa.jpg",
            "image_attribution": "Curated local photo",
        },
    )

    res = client.post(
        "/api/ai-recipe",
        json={"ingredients": ["Rice", "Potato"], "style": "indian", "cuisine": "South Indian"},
    )
    assert res.status_code == 200
    assert "charset=utf-8" in res.content_type.lower()
    recipe = res.get_json()["recipe"]
    assert "\u2013" in recipe["title"]
    assert "crêpe" in recipe["description"]
    assert recipe["image_url"] == "/images/recipes/01-classic-masala-dosa.jpg"


def test_gemini_response_schema_builds_without_default_value_error():
    from google.genai import _transformers as t
    from models.schemas import AIRecipeGeminiSchema

    schema = t.t_schema(None, AIRecipeGeminiSchema)
    assert schema is not None


@pytest.mark.parametrize(
    "aq_token",
    [
        "AQ.Ab8RN6ValidNewFormatGeminiKey1234567890",
    ],
)
def test_aq_format_gemini_keys_accepted_and_never_logged(caplog, client, monkeypatch, aq_token):
    import logging
    from ai_engine import validate_ai_startup
    from config import Config

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", aq_token)
    valid, code, _ = Config.inspect_gemini_key()
    assert valid is True and code == "OK"

    health = client.get("/api/health").get_json()
    assert health["ai_configured"] is True
    assert health["ai_status"] == "OK"

    with caplog.at_level(logging.INFO, logger="recipebot.ai"):
        ok, _ = validate_ai_startup()
    assert ok is True
    assert aq_token not in caplog.text


@pytest.mark.parametrize(
    "bad_token",
    [
        "ya29.a0AfFakeOAuthToken1234567890",
        "Bearer ya29.SomeBearerTokenValue",
        '{"type": "service_account", "project_id": "demo"}',
    ],
)
def test_oauth_or_cloud_tokens_rejected_with_actionable_message(client, monkeypatch, bad_token):
    monkeypatch.setattr("config.Config.GEMINI_API_KEY", bad_token)
    health = client.get("/api/health").get_json()
    assert health["ai_configured"] is False
    assert health["ai_status"] == "AI_KEY_INVALID_TYPE"

    res = client.post("/api/chat", json={"message": "How do I prepare dosa?"})
    assert res.status_code == 401
    body = res.get_json()
    assert body["code"] == "AI_KEY_INVALID_TYPE"
    assert bad_token not in body["error"]


def test_deprecated_model_falls_back_cleanly(client, monkeypatch):
    calls = []

    class FakeResp:
        text = "Heat tawa and spread dosa batter evenly."

    class FallbackModels:
        def generate_content(self, **kwargs):
            calls.append(kwargs["model"])
            if kwargs["model"] == "gemini-2.5-flash":
                raise RuntimeError("404 NOT_FOUND: This model models/gemini-2.5-flash is no longer available")
            return FakeResp()

    class FallbackClient:
        models = FallbackModels()

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "AQ.Ab8RN6ValidNewFormatGeminiKey1234567890")
    monkeypatch.setattr("config.Config.GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr("ai_engine._get_client", lambda: FallbackClient())

    res = client.post("/api/chat", json={"message": "How do I prepare dosa?"})
    assert res.status_code == 200
    body = res.get_json()
    assert body["reply"] == "Heat tawa and spread dosa batter evenly."
    assert calls[0] == "gemini-2.5-flash"
    assert calls[1] == "gemini-3.5-flash-lite"


def test_quoted_env_key_is_cleaned_and_startup_validation_hides_secret(caplog, monkeypatch):
    import logging
    from ai_engine import validate_ai_startup
    from config import Config

    fake_secret = "AIzaSyFakeSecretNeverLogMe987654321"
    monkeypatch.setattr("config.Config.GEMINI_API_KEY", f'  "{fake_secret}"  ')
    assert Config.get_cleaned_gemini_key() == fake_secret
    valid, code, _ = Config.inspect_gemini_key()
    assert valid is True and code == "OK"

    with caplog.at_level(logging.INFO, logger="recipebot.ai"):
        ok, _ = validate_ai_startup()
    assert ok is True
    assert fake_secret not in caplog.text


@pytest.mark.parametrize(
    "exc_factory,expected_status,expected_code",
    [
        (lambda: RuntimeError("401 UNAUTHENTICATED: API key not valid. ACCESS_TOKEN_TYPE_UNSUPPORTED"), 401, "AI_AUTH_FAILED"),
        (lambda: RuntimeError("429 RESOURCE_EXHAUSTED: Quota exceeded for quota metric"), 429, "AI_QUOTA_EXCEEDED"),
        (lambda: RuntimeError("404 NOT_FOUND: models/gemini-bad is not found"), 400, "AI_MODEL_UNAVAILABLE"),
        (lambda: ConnectionError("Connection timed out while contacting API"), 503, "AI_NETWORK_ERROR"),
    ],
)
def test_upstream_gemini_error_classification(client, monkeypatch, exc_factory, expected_status, expected_code):
    class FailingModels:
        def generate_content(self, **_kwargs):
            raise exc_factory()

    class FailingClient:
        models = FailingModels()

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "AIzaSyDummyValidAsciiKeyForUnitTest123")
    monkeypatch.setattr("ai_engine._get_client", lambda: FailingClient())

    res = client.post("/api/chat", json={"message": "dosa"})
    assert res.status_code == expected_status
    body = res.get_json()
    assert body["code"] == expected_code


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:5173",
        "https://recipebot-ai.vercel.app",
        "https://recipebot-ai-git-main-demo.vercel.app",
        "https://recipe-chatbot-git-main-shyamsundarbhat580-9620s-projects.vercel.app",
        "https://recipebot-web.onrender.com",
    ],
)
def test_cors_allows_localhost_and_vercel_domains(client, origin):
    res = client.get("/api/health", headers={"Origin": origin})
    assert res.status_code == 200
    assert res.headers.get("Access-Control-Allow-Origin") == origin

    preflight = client.options(
        "/api/chat",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert preflight.status_code in (200, 204)
    assert preflight.headers.get("Access-Control-Allow-Origin") == origin


def test_gunicorn_config_binds_platform_port(monkeypatch):
    import runpy

    monkeypatch.setenv("PORT", "8080")
    ns = runpy.run_path(str(Path(__file__).resolve().parents[1] / "gunicorn.conf.py"))
    assert ns["bind"] == "0.0.0.0:8080"
    assert ns["workers"] == 1


def test_chat_accepts_long_history_replies_and_rejects_blank_message(client, monkeypatch):
    class FakeResp:
        text = "Here is a shorter summary step list."

    class FakeModels:
        def generate_content(self, **_kwargs):
            return FakeResp()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "AQ.Ab8RN6ValidNewFormatGeminiKey1234567890")
    monkeypatch.setattr("ai_engine._get_client", lambda: FakeClient())

    long_history_reply = "Step detail. " * 450  # > 5000 chars (would previously 400 on >4000)
    res_ok = client.post(
        "/api/chat",
        json={
            "message": "Summarize that",
            "history": [
                {"role": "user", "content": "Give full biryani recipe"},
                {"role": "assistant", "content": long_history_reply},
            ],
        },
    )
    assert res_ok.status_code == 200
    assert res_ok.get_json()["reply"] == "Here is a shorter summary step list."

    res_blank = client.post("/api/chat", json={"message": "   "})
    assert res_blank.status_code == 400


def test_chat_guided_cooking_recipe_context_injected(client, monkeypatch):
    captured = {}

    class FakeResp:
        text = "Lower the flame to medium and simmer uncovered for 3 minutes to thicken."

    class FakeModels:
        def generate_content(self, **kwargs):
            captured["system_instruction"] = kwargs["config"].system_instruction
            return FakeResp()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr("config.Config.GEMINI_API_KEY", "AQ.Ab8RN6ValidNewFormatGeminiKey1234567890")
    monkeypatch.setattr("ai_engine._get_client", lambda: FakeClient())

    res = client.post(
        "/api/chat",
        json={
            "message": "Why is my curry too watery?",
            "dietary_preference": "vegetarian",
            "allergies": ["nuts"],
            "recipe_context": {
                "recipe_title": "Paneer Butter Masala",
                "cuisine": "North Indian",
                "current_step_number": 3,
                "total_steps": 5,
                "current_step_text": "Add tomato puree and simmer until rich.",
                "ingredients": ["Paneer (250g)", "Tomato (3 medium)"],
            },
        },
    )
    assert res.status_code == 200
    sys_inst = captured["system_instruction"]
    assert "Paneer Butter Masala" in sys_inst
    assert "Step (3 of 5)" in sys_inst
    assert "Add tomato puree and simmer until rich." in sys_inst
    assert "Paneer (250g)" in sys_inst


def test_cooking_progress_persistence_and_completion(client):
    init_res = client.get("/api/cooking-progress/1")
    assert init_res.status_code == 200
    assert init_res.get_json()["progress"]["current_step"] == 0
    assert init_res.get_json()["progress"]["is_completed"] is False

    put_res = client.put(
        "/api/cooking-progress/1",
        json={"current_step": 2, "completed_steps": [0, 1], "is_completed": False},
    )
    assert put_res.status_code == 200
    prog = put_res.get_json()["progress"]
    assert prog["current_step"] == 2
    assert prog["completed_steps"] == [0, 1]

    done_res = client.post("/api/cooking-progress/1/complete")
    assert done_res.status_code == 200
    done_prog = done_res.get_json()["progress"]
    assert done_prog["is_completed"] is True
    assert len(done_prog["completed_steps"]) >= 4


def test_recipes_allergy_filter_case_dedup_and_security_headers(client):
    res = client.get("/api/recipes?allergies=dairy&limit=80")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    for r in res.get_json()["recipes"]:
        assert "dairy" not in [a.lower() for a in r["allergens"]]
        ing_norms = [i["normalized_name"] for i in r["ingredients"]]
        assert "paneer" not in ing_norms
        assert "curd" not in ing_norms

    # Case-insensitive duplicate prevention on save-ai for existing recipe title
    dup_res = client.post(
        "/api/recipes/save-ai",
        json={
            "title": "classic masala dosa",
            "description": "Crispy fermented rice crepe with potato filling.",
            "cuisine": "South Indian",
            "dietary_category": "vegan",
            "prep_time_minutes": 10,
            "cook_time_minutes": 15,
            "difficulty": "Easy",
            "servings": 2,
            "ingredients": [
                {"name": "Rice", "quantity": "1 cup", "available": True},
                {"name": "Potato", "quantity": "2 medium", "available": True},
            ],
            "instructions": ["Make batter.", "Cook crisp dosa."],
        },
    )
    assert dup_res.status_code == 200
    assert dup_res.get_json()["recipe"]["title"] == "Classic Masala Dosa"


def test_root_backend_url_returns_ok(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert body["health_endpoint"] == "/api/health"

