"""Application configuration loaded from backend/.env and environment variables."""

import os
import re
from pathlib import Path
from typing import Pattern
from urllib.parse import urlparse
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

# Load backend/.env explicitly and override stale OS-level Gemini variables
load_dotenv(ENV_FILE, override=True)

DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "http://localhost:4173,"
    "capacitor://localhost,"
    "http://localhost,"
    "https://localhost"
)


def _clean_env_value(raw: str) -> str:
    """Strip surrounding whitespace and matching quotation marks from .env values."""
    val = (raw or "").strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        val = val[1:-1].strip()
    return val


class Config:
    """Central configuration for RecipeBot AI backend."""

    FLASK_ENV: str = _clean_env_value(os.getenv("FLASK_ENV", "production" if os.getenv("RENDER") or os.getenv("RAILWAY_ENVIRONMENT") else "development")) or "development"
    PORT: int = int(_clean_env_value(os.getenv("PORT", "5000")) or "5000")

    _db_path = _clean_env_value(os.getenv("DATABASE_PATH", "recipebot.db")) or "recipebot.db"
    DATABASE_PATH: str = (
        _db_path
        if os.path.isabs(_db_path)
        else str(BASE_DIR / _db_path)
    )

    ALLOWED_ORIGINS: list[str] = [
        origin.strip().rstrip("/")
        for origin in os.getenv("ALLOWED_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
        if origin.strip()
    ]

    FRONTEND_URL: str = _clean_env_value(os.getenv("FRONTEND_URL", "")).rstrip("/")
    ALLOW_VERCEL_ORIGINS: bool = _clean_env_value(
        os.getenv("ALLOW_VERCEL_ORIGINS", "true")
    ).lower() in ("1", "true", "yes")
    ALLOW_RENDER_ORIGINS: bool = _clean_env_value(
        os.getenv("ALLOW_RENDER_ORIGINS", "true")
    ).lower() in ("1", "true", "yes")

    GEMINI_API_KEY: str = _clean_env_value(os.getenv("GEMINI_API_KEY", ""))
    GEMINI_MODEL: str = _clean_env_value(os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")) or "gemini-3.5-flash-lite"
    AI_RATE_LIMIT_PER_MINUTE: int = int(
        _clean_env_value(os.getenv("AI_RATE_LIMIT_PER_MINUTE", "20")) or "20"
    )

    @staticmethod
    def _normalize_origin(raw: str) -> str:
        """Normalize an origin string (keeping scheme://host[:port], stripping trailing paths)."""
        clean = (raw or "").strip().rstrip("/")
        if not clean:
            return ""
        if clean.startswith(("http://", "https://", "capacitor://")):
            parsed = urlparse(clean)
            if parsed.scheme and parsed.netloc:
                return f"{parsed.scheme}://{parsed.netloc}"
        return clean

    @classmethod
    def get_cors_origins(cls) -> list[str | Pattern[str]]:
        """Build allowed CORS origins for localhost dev, Capacitor mobile, Render, and Vercel."""
        origins: list[str | Pattern[str]] = []
        seen: set[str] = set()

        frontend_candidates = [
            part.strip()
            for part in (cls.FRONTEND_URL or "").split(",")
            if part.strip()
        ]
        for item in [*cls.ALLOWED_ORIGINS, *frontend_candidates]:
            clean = cls._normalize_origin(item)
            if clean and clean not in seen:
                seen.add(clean)
                origins.append(clean)

        if cls.ALLOW_VERCEL_ORIGINS:
            origins.append(re.compile(r"^https://[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.vercel\.app$"))
        if cls.ALLOW_RENDER_ORIGINS:
            origins.append(re.compile(r"^https://[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.onrender\.com$"))

        return origins

    @classmethod
    def get_cleaned_gemini_key(cls) -> str:
        """Return sanitized GEMINI_API_KEY without spaces or wrapping quotes."""
        return _clean_env_value(cls.GEMINI_API_KEY)

    @classmethod
    def has_conflicting_google_api_key(cls) -> bool:
        """Return True if GOOGLE_API_KEY is set differently in the process environment."""
        g_key = _clean_env_value(os.getenv("GOOGLE_API_KEY", ""))
        gem_key = cls.get_cleaned_gemini_key()
        return bool(g_key and gem_key and g_key != gem_key)

    @classmethod
    def inspect_gemini_key(cls) -> tuple[bool, str, str]:
        """Validate GEMINI_API_KEY presence and format without rejecting newer AQ.* keys."""
        key = cls.get_cleaned_gemini_key()
        if not key or key == "your_gemini_api_key_here":
            return (
                False,
                "AI_NOT_CONFIGURED",
                "Gemini API key is missing. Set GEMINI_API_KEY in backend/.env to enable AI features.",
            )

        lower = key.lower()
        if key.startswith("ya29.") or lower.startswith("bearer ") or key.startswith("{"):
            return (
                False,
                "AI_KEY_INVALID_TYPE",
                "Invalid GEMINI_API_KEY credential type in backend/.env: OAuth Bearer tokens ('ya29.') or Service Account JSON cannot be used as a Gemini API key. Configure a Google AI Studio Gemini API key in backend/.env.",
            )

        if not key.isascii() or any(ch.isspace() for ch in key) or key.startswith("#"):
            return (
                False,
                "AI_KEY_INVALID",
                "Invalid GEMINI_API_KEY format in backend/.env: API key must be a single ASCII token without spaces, comments, or non-ASCII characters.",
            )

        return True, "OK", ""

    @classmethod
    def validate_gemini_key(cls) -> tuple[bool, str]:
        """Validate that GEMINI_API_KEY is present, ASCII-safe, and usable."""
        valid, _code, reason = cls.inspect_gemini_key()
        return valid, reason
