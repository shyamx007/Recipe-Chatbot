"""Dynamic food image resolution for seeded and AI-generated recipes."""

import json
import re
import urllib.parse
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import requests

MANIFEST_PATH = Path(__file__).resolve().parents[1] / "image_manifest.json"
RECIPES_IMG_DIR = Path(__file__).resolve().parents[2] / "frontend" / "public" / "images" / "recipes"

KEYWORD_TO_CATEGORY_SVG: list[tuple[tuple[str, ...], str]] = [
    (("dosa", "uttapam"), "/images/dishes/dosa.svg"),
    (("idli", "vada"), "/images/dishes/idli.svg"),
    (("biryani", "pulao", "pulav"), "/images/dishes/biryani.svg"),
    (("fried rice",), "/images/dishes/fried_rice.svg"),
    (("noodle", "hakka", "chow"), "/images/dishes/noodles.svg"),
    (("pasta", "spaghetti", "penne", "alfredo", "lasagna"), "/images/dishes/pasta.svg"),
    (("pizza",), "/images/dishes/pizza.svg"),
    (("taco", "burrito", "quesadilla", "enchilada", "nacho", "fajita"), "/images/dishes/tacos.svg"),
    (("soup", "broth"), "/images/dishes/soup.svg"),
    (("salad",), "/images/dishes/salad.svg"),
    (("paneer",), "/images/dishes/paneer_curry.svg"),
    (("fish", "prawn", "salmon"), "/images/dishes/fish_curry.svg"),
    (("chicken",), "/images/dishes/chicken_curry.svg"),
    (("egg", "omelette", "frittata"), "/images/dishes/egg_dish.svg"),
    (("dal", "lentil", "chana", "rajma", "sambar"), "/images/dishes/dal.svg"),
    (("paratha", "roti", "chapati", "naan"), "/images/dishes/roti_paratha.svg"),
    (("rice", "pongal", "risotto", "khichdi"), "/images/dishes/rice_dish.svg"),
    (("upma", "toast", "oats", "smoothie", "breakfast"), "/images/dishes/breakfast.svg"),
]


@lru_cache(maxsize=1)
def _load_manifest() -> dict[str, dict[str, Any]]:
    if not MANIFEST_PATH.exists():
        return {}
    try:
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def reload_manifest() -> None:
    """Clear cached manifest after seed/manifest updates."""
    _load_manifest.cache_clear()


def _tokenize(text: str) -> set[str]:
    stop = {"with", "and", "style", "classic", "homemade", "quick", "easy", "healthy", "special", "bowl", "one", "pan"}
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    return words - stop


def _search_themealdb(query: str) -> Optional[tuple[str, str]]:
    try:
        resp = requests.get(
            "https://www.themealdb.com/api/json/v1/1/search.php",
            params={"s": query},
            timeout=3,
        )
        if resp.ok:
            meals = resp.json().get("meals") or []
            if meals and meals[0].get("strMealThumb"):
                return meals[0]["strMealThumb"], f"TheMealDB ({meals[0].get('strMeal', query)})"
    except Exception:
        pass
    return None


def _search_wikipedia(query: str) -> Optional[tuple[str, str]]:
    try:
        slug = urllib.parse.quote(query.strip().replace(" ", "_"))
        resp = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}",
            timeout=3,
            headers={"User-Agent": "RecipeBotAI/1.0"},
        )
        if resp.ok:
            data = resp.json()
            img = (data.get("originalimage") or data.get("thumbnail") or {}).get("source")
            if img and not img.lower().endswith(".svg"):
                return img, f"Wikipedia ({data.get('title', query)})"
    except Exception:
        pass
    return None


def _best_local_photo_match(title: str, cuisine: str = "", ingredients: Optional[list[str]] = None) -> Optional[dict[str, Any]]:
    manifest = _load_manifest()
    if not manifest:
        return None

    title_lower = (title or "").strip().lower()
    for seeded_title, info in manifest.items():
        if seeded_title.lower() == title_lower:
            return info

    query_tokens = _tokenize(title)
    if ingredients:
        for ing in ingredients[:5]:
            query_tokens |= _tokenize(ing)

    best_score = 0.0
    best_entry = None
    for seeded_title, info in manifest.items():
        seeded_tokens = _tokenize(seeded_title)
        overlap = len(query_tokens & seeded_tokens)
        if overlap == 0:
            continue
        score = overlap / max(len(seeded_tokens), 1) + (0.25 * overlap)
        if score > best_score:
            best_score = score
            best_entry = info

    if best_entry and best_score >= 0.45:
        return best_entry
    return None


def _category_svg_fallback(title: str, cuisine: str = "") -> str:
    combined = f"{title} {cuisine}".lower()
    for keywords, svg_path in KEYWORD_TO_CATEGORY_SVG:
        if any(k in combined for k in keywords):
            return svg_path
    return "/images/dishes/biryani.svg"


def resolve_recipe_image(
    title: str,
    cuisine: str = "",
    ingredients: Optional[list[str]] = None,
    allow_remote: bool = True,
) -> dict[str, str]:
    """
    Resolve a relevant food photograph for a recipe title:
    1. Exact local manifest photo if seeded.
    2. Live TheMealDB / Wikipedia photo search for novel AI-generated recipes.
    3. Closest matching local food photograph from our curated library.
    4. Category-specific dish illustration fallback.
    """
    manifest = _load_manifest()
    for seeded_title, info in manifest.items():
        if seeded_title.lower() == (title or "").strip().lower():
            return {
                "image_url": info["image_url"],
                "image_attribution": info.get("attribution", "Local curated dish photo"),
            }

    if allow_remote and title:
        # Try full title and concise 2-word head on TheMealDB, then Wikipedia
        clean_words = [w for w in re.findall(r"[A-Za-z]+", title) if w.lower() not in {"quick", "healthy", "easy", "homemade", "style"}]
        candidates = [title]
        if len(clean_words) >= 2:
            candidates.append(" ".join(clean_words[-2:]))
            candidates.append(" ".join(clean_words[:2]))

        for q in candidates:
            hit = _search_themealdb(q)
            if hit:
                return {"image_url": hit[0], "image_attribution": hit[1]}
        for q in candidates[:2]:
            hit = _search_wikipedia(q)
            if hit:
                return {"image_url": hit[0], "image_attribution": hit[1]}

    local_hit = _best_local_photo_match(title, cuisine, ingredients)
    if local_hit:
        return {
            "image_url": local_hit["image_url"],
            "image_attribution": local_hit.get("attribution", "Curated dish photo"),
        }

    return {
        "image_url": _category_svg_fallback(title, cuisine),
        "image_attribution": "RecipeBot AI Dish Illustration",
    }
