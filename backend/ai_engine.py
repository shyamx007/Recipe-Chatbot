"""Google Gemini AI integration using the official google-genai Python SDK."""

import json
import logging
import os
import re
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from config import Config
from models.schemas import (
    AIRecipeGeminiSchema,
    AIRecipeRequest,
    AIRecipeResponse,
    ChatRequest,
)
from services.image_resolver import resolve_recipe_image

logger = logging.getLogger("recipebot.ai")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s")
    )
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

FALLBACK_GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
]


class AIServiceError(Exception):
    """Structured exception for AI configuration, API, or validation errors."""

    def __init__(self, message: str, code: str = "AI_ERROR", status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def _sanitize_error_text(raw: str) -> str:
    """Redact any API key or credential fragments from error details."""
    text = str(raw or "")
    key = Config.get_cleaned_gemini_key()
    if key and len(key) > 6:
        text = text.replace(key, "[REDACTED]")
    text = re.sub(r"AIza[0-9A-Za-z\-_]{8,}", "[REDACTED_API_KEY]", text)
    text = re.sub(r"AQ\.[0-9A-Za-z\-_.]{8,}", "[REDACTED_API_KEY]", text)
    text = re.sub(r"ya29\.[0-9A-Za-z\-_.]{8,}", "[REDACTED_TOKEN]", text)
    return text


def is_gemini_configured() -> bool:
    """Return True if a valid Gemini API key is configured."""
    valid, _code, _reason = Config.inspect_gemini_key()
    return valid


def _get_model_name() -> str:
    """Return an ASCII-safe Gemini model identifier."""
    model = (Config.GEMINI_MODEL or "gemini-3.5-flash-lite").strip()
    if not model.isascii() or any(ch.isspace() for ch in model):
        logger.warning(
            "Invalid non-ASCII GEMINI_MODEL value; falling back to gemini-3.5-flash-lite."
        )
        return "gemini-3.5-flash-lite"
    return model


def _candidate_models(primary_model: str) -> list[str]:
    """Return ordered list starting with the configured model, then safe fallbacks."""
    seen: set[str] = set()
    ordered: list[str] = []
    for m in [primary_model, *FALLBACK_GEMINI_MODELS]:
        if m and m not in seen:
            seen.add(m)
            ordered.append(m)
    return ordered


def validate_ai_startup() -> tuple[bool, str]:
    """Validate backend Gemini configuration on startup without logging secret values."""
    valid, code, reason = Config.inspect_gemini_key()
    model_name = _get_model_name()

    if Config.has_conflicting_google_api_key():
        logger.warning(
            "Both GOOGLE_API_KEY and GEMINI_API_KEY are set in environment; RecipeBot AI explicitly uses GEMINI_API_KEY from backend/.env."
        )

    if os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "").lower() in ("1", "true", "yes"):
        logger.warning(
            "GOOGLE_GENAI_USE_VERTEXAI is set in environment; forcing vertexai=False for Gemini Developer API key authentication."
        )

    if not valid:
        logger.warning(
            "Gemini startup validation notice [%s]: %s (Model configured: %s). Offline/database features remain active.",
            code,
            reason,
            model_name,
        )
        return False, reason

    api_key = Config.get_cleaned_gemini_key()
    key_family = "AQ.*" if api_key.startswith("AQ.") else "AIza*" if api_key.startswith("AIza") else "custom"
    logger.info(
        "Gemini startup validation passed (key_format=%s, key_length=%d, model=%s, auth=x-goog-api-key, vertexai=False).",
        key_family,
        len(api_key),
        model_name,
    )
    return True, "ok"


def _get_client() -> genai.Client:
    """Instantiate the official Google GenAI client using x-goog-api-key authentication."""
    valid, code, reason = Config.inspect_gemini_key()
    if not valid:
        status_map = {
            "AI_NOT_CONFIGURED": 503,
            "AI_KEY_INVALID": 400,
            "AI_KEY_INVALID_TYPE": 401,
        }
        raise AIServiceError(
            reason,
            code=code,
            status_code=status_map.get(code, 400),
        )

    api_key = Config.get_cleaned_gemini_key()
    # Explicitly pass api_key, vertexai=False (x-goog-api-key), and 30s request timeout
    # so stalled upstream calls never hang Gunicorn threads.
    return genai.Client(
        api_key=api_key,
        vertexai=False,
        http_options=types.HttpOptions(timeout=30000),
    )


def _should_fallback_model(exc: Exception) -> bool:
    """Return True when a configured model is unavailable/deprecated (404) or temporarily overloaded (503)."""
    http_code = getattr(exc, "code", None)
    upper = str(exc).upper()
    if http_code in (404, 503):
        return True
    return any(
        tok in upper
        for tok in (
            "404 ",
            "NOT_FOUND",
            "NO LONGER AVAILABLE",
            "503 ",
            "UNAVAILABLE",
            "HIGH DEMAND",
        )
    )


def _generate_with_model_fallback(
    client: genai.Client,
    primary_model: str,
    contents: Any,
    config: types.GenerateContentConfig,
) -> tuple[Any, str]:
    """Call generate_content on primary_model and fallback only on deprecated/overloaded model errors."""
    last_exc: Exception | None = None
    candidates = _candidate_models(primary_model)
    for idx, model_name in enumerate(candidates):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            if idx > 0:
                logger.info(
                    "Switched from %s to supported available model %s.",
                    primary_model,
                    model_name,
                )
            return response, model_name
        except Exception as exc:
            last_exc = exc
            if idx < len(candidates) - 1 and _should_fallback_model(exc):
                logger.warning(
                    "Model %s unavailable (%s); trying fallback model %s.",
                    model_name,
                    _sanitize_error_text(str(exc))[:140],
                    candidates[idx + 1],
                )
                continue
            raise
    assert last_exc is not None
    raise last_exc


def _classify_gemini_exception(exc: Exception, model_name: str) -> AIServiceError:
    """Map Google GenAI / transport exceptions to safe, actionable HTTP errors."""
    safe_msg = _sanitize_error_text(str(exc))
    upper = safe_msg.upper()
    http_code = getattr(exc, "code", None)

    if http_code in (401, 403) or any(
        tok in upper
        for tok in (
            "UNAUTHENTICATED",
            "API_KEY_INVALID",
            "ACCESS_TOKEN_TYPE_UNSUPPORTED",
            "API KEY NOT VALID",
            "PERMISSION_DENIED",
            "401 ",
            "403 ",
        )
    ):
        return AIServiceError(
            "Gemini API authentication failed. Verify that GEMINI_API_KEY in backend/.env is complete, not duplicated or truncated, and permitted for Google AI Studio / Generative Language API.",
            code="AI_AUTH_FAILED",
            status_code=401,
        )

    if http_code == 429 or any(
        tok in upper for tok in ("429 ", "RESOURCE_EXHAUSTED", "QUOTA", "RATE LIMIT")
    ):
        return AIServiceError(
            "Gemini API quota or rate limit exceeded. Please wait a moment and try again.",
            code="AI_QUOTA_EXCEEDED",
            status_code=429,
        )

    if http_code == 404 or any(
        tok in upper for tok in ("404 ", "NOT_FOUND", "NOT FOUND", "IS NOT SUPPORTED", "UNKNOWN MODEL")
    ):
        return AIServiceError(
            f"Configured Gemini model '{model_name}' is unavailable or unsupported for this API key. Set GEMINI_MODEL=gemini-3.5-flash-lite in backend/.env.",
            code="AI_MODEL_UNAVAILABLE",
            status_code=400,
        )

    if isinstance(exc, (ConnectionError, TimeoutError, OSError)) or any(
        tok in upper for tok in ("CONNECT", "TIMEOUT", "TIMED OUT", "NAME RESOLUTION", "NETWORK", "SSL", "DNS")
    ):
        return AIServiceError(
            "Unable to reach Google Gemini API due to a network or timeout error. Check your internet connection and retry.",
            code="AI_NETWORK_ERROR",
            status_code=503,
        )

    return AIServiceError(
        f"Gemini API request failed: {safe_msg}",
        code="GEMINI_API_ERROR",
        status_code=502,
    )


def _extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Safely extract and parse JSON from model response text."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIServiceError(
            f"AI returned malformed JSON that failed validation: {exc}",
            code="AI_INVALID_JSON",
            status_code=502,
        ) from exc
    if not isinstance(parsed, dict):
        raise AIServiceError(
            "AI response JSON must be an object.",
            code="AI_INVALID_JSON",
            status_code=502,
        )
    return parsed


def validate_ai_recipe_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate an AI recipe JSON object against the strict AIRecipeResponse Pydantic schema."""
    try:
        validated = AIRecipeResponse.model_validate(payload)
    except ValidationError as exc:
        raise AIServiceError(
            f"AI recipe response failed schema validation: {exc.errors()[0]['msg']}",
            code="AI_SCHEMA_VALIDATION_FAILED",
            status_code=502,
        ) from exc
    data = validated.model_dump()
    data["total_time_minutes"] = data["prep_time_minutes"] + data["cook_time_minutes"]
    data["is_ai_generated"] = True
    return data


def generate_ai_recipe(req: AIRecipeRequest) -> dict[str, Any]:
    """Generate and strictly validate a custom recipe using Google Gemini."""
    client = _get_client()

    style_directives = {
        "standard": "Create a practical, flavorful, well-balanced home-cooked recipe.",
        "indian": "Create an authentic, aromatic Indian recipe (South or North Indian style unless a specific cuisine is specified).",
        "quick": "Create a fast recipe that takes 25 minutes or less total time with minimal cleanup.",
        "healthy": "Create a nutritious, balanced, lighter recipe rich in vegetables/protein with moderate oil.",
        "alternative": "Create a distinctly different creative recipe from any previously suggested titles.",
        "substitution": "Focus heavily on practical ingredient substitutions based on the user's request.",
    }

    allergies_text = ", ".join(req.allergies) if req.allergies else "None"
    previous_text = ", ".join(req.previous_titles) if req.previous_titles else "None"
    sub_text = req.substitution_query.strip() or "None"

    prompt = f"""You are RecipeBot AI, an expert culinary chef and nutrition-aware recipe engineer.
Generate ONE complete, realistic, accurate recipe as a strict JSON object matching the requested schema.

User Available Ingredients: {", ".join(req.ingredients)}
Recipe Style Goal: {style_directives.get(req.style, style_directives["standard"])}
Preferred Cuisine: {req.cuisine}
Dietary Restriction (MUST STRICTLY OBEY): {req.dietary_preference}
Allergies to STRICTLY AVOID (NEVER include): {allergies_text}
Target Servings: {req.servings}
Substitution Request: {sub_text}
Previously Suggested Titles to Avoid Repeating: {previous_text}

Rules:
1. Mark each ingredient item `available: true` if the user listed it or if it's basic water/salt, otherwise `available: false`.
2. List any non-pantry missing ingredients in `missing_ingredients`.
3. Provide realistic quantities scaled for {req.servings} servings.
4. Provide clear numbered-style step strings in `instructions`, practical `cooking_tips`, and helpful `substitutions`.
5. `dietary_category` MUST be one of: "vegetarian", "vegan", "egg", "non-vegetarian".
6. `difficulty` MUST be one of: "Easy", "Medium", "Hard".
"""

    model_name = _get_model_name()
    logger.info(
        "Generating AI recipe (model=%s, style=%s, cuisine=%s, ingredients=%d)",
        model_name,
        req.style,
        req.cuisine,
        len(req.ingredients),
    )
    try:
        response, used_model = _generate_with_model_fallback(
            client=client,
            primary_model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.6,
                response_mime_type="application/json",
                response_schema=AIRecipeGeminiSchema,
            ),
        )
    except Exception as exc:
        classified = _classify_gemini_exception(exc, model_name)
        logger.error("Gemini AI recipe generation failed [%s]: %s", classified.code, classified.message)
        raise classified from exc

    raw_text = getattr(response, "text", None) or ""
    if not raw_text:
        raise AIServiceError(
            "Gemini API returned an empty response.",
            code="GEMINI_EMPTY_RESPONSE",
            status_code=502,
        )

    parsed = _extract_json_payload(raw_text)
    validated = validate_ai_recipe_payload(parsed)
    img_info = resolve_recipe_image(
        title=validated["title"],
        cuisine=validated.get("cuisine", ""),
        ingredients=[item["name"] for item in validated.get("ingredients", [])],
        allow_remote=True,
    )
    validated["image_url"] = img_info["image_url"]
    validated["image_attribution"] = img_info.get("image_attribution", "")
    validated["model"] = used_model
    return validated


def chat_with_assistant(req: ChatRequest) -> dict[str, Any]:
    """Run a context-aware cooking conversation using Google Gemini."""
    client = _get_client()

    recipe_ctx_block = ""
    if req.recipe_context:
        rc = req.recipe_context
        ing_summary = ", ".join(rc.ingredients[:30]) if rc.ingredients else "Not listed"
        recipe_ctx_block = (
            f"\nActive Guided Cooking Context:"
            f"\n- Recipe: {rc.recipe_title}" + (f" ({rc.cuisine})" if rc.cuisine else "") +
            f"\n- Current Step ({rc.current_step_number} of {rc.total_steps}): {rc.current_step_text}"
            f"\n- Recipe Ingredients: {ing_summary}"
            "\nTailor your answer directly to help the user with this exact step and dish."
        )

    system_instruction = (
        "You are RecipeBot AI ('Your Personal Smart Cooking Assistant'), a friendly, knowledgeable "
        "culinary and Indian/global home-cooking assistant. Give clear, concise, practical cooking advice, "
        "exact cooking times, ingredient substitutions, and step-by-step suggestions. "
        "Respond in the same language the user writes in (such as English, Kannada, Hindi, Tamil, or others) "
        "while preserving Unicode script cleanly. "
        f"Respect the user's dietary preference: '{req.dietary_preference}'. "
        f"Strictly avoid allergens: {', '.join(req.allergies) if req.allergies else 'None'}. "
        f"User's current pantry ingredients: {', '.join(req.available_ingredients) if req.available_ingredients else 'Not specified'}. "
        f"{recipe_ctx_block}"
        "\nIf the question is unrelated to food, cooking, nutrition, or kitchen skills, politely steer back to cooking."
    )

    contents: list[types.Content] = []
    for msg in req.history[-12:]:
        role = "model" if msg.role == "assistant" else "user"
        # Ensure conversation contents start with a user turn for strict model compatibility
        if not contents and role == "model":
            continue
        # Merge consecutive same-role turns so Gemini turn alternation stays valid
        if contents and contents[-1].role == role:
            prev_text = contents[-1].parts[0].text or ""
            contents[-1] = types.Content(
                role=role,
                parts=[types.Part.from_text(text=f"{prev_text}\n\n{msg.content}")],
            )
        else:
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.content)],
                )
            )
    if contents and contents[-1].role == "user":
        prev_text = contents[-1].parts[0].text or ""
        contents[-1] = types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"{prev_text}\n\n{req.message}")],
        )
    else:
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=req.message)],
            )
        )

    model_name = _get_model_name()
    logger.info(
        "Sending chat message to Gemini (model=%s, msg_chars=%d, history_turns=%d)",
        model_name,
        len(req.message),
        len(req.history),
    )
    try:
        response, used_model = _generate_with_model_fallback(
            client=client,
            primary_model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.7,
                max_output_tokens=1024,
            ),
        )
    except Exception as exc:
        classified = _classify_gemini_exception(exc, model_name)
        logger.error("Gemini chat request failed [%s]: %s", classified.code, classified.message)
        raise classified from exc

    try:
        raw_reply = getattr(response, "text", None)
    except Exception:
        raw_reply = None
    reply = (raw_reply or "").strip()
    if not reply:
        raise AIServiceError(
            "The cooking assistant could not generate a reply for that prompt. Try rephrasing your cooking question.",
            code="GEMINI_EMPTY_RESPONSE",
            status_code=502,
        )

    return {
        "reply": reply,
        "model": used_model,
    }
