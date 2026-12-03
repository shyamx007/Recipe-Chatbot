"""Ingredient normalization and synonym resolution utilities."""

import re

ALIASES: dict[str, str] = {
    "chilli": "green chilli",
    "chillies": "green chilli",
    "green chili": "green chilli",
    "green chilies": "green chilli",
    "green chillies": "green chilli",
    "hari mirch": "green chilli",
    "curd": "curd",
    "yogurt": "curd",
    "yoghurt": "curd",
    "dahi": "curd",
    "paneer": "paneer",
    "cottage cheese": "paneer",
    "atta": "wheat",
    "whole wheat flour": "wheat",
    "wheat flour": "wheat",
    "maida": "all-purpose flour",
    "flour": "all-purpose flour",
    "besan": "gram flour",
    "gram flour": "gram flour",
    "chickpea flour": "gram flour",
    "cilantro": "coriander leaves",
    "coriander": "coriander leaves",
    "dhaniya": "coriander leaves",
    "potatoes": "potato",
    "aloo": "potato",
    "tomatoes": "tomato",
    "tamatar": "tomato",
    "onions": "onion",
    "pyaz": "onion",
    "carrots": "carrot",
    "gajar": "carrot",
    "green peas": "peas",
    "matar": "peas",
    "french beans": "beans",
    "green beans": "beans",
    "eggs": "egg",
    "anda": "egg",
    "garam masala": "spices",
    "turmeric": "spices",
    "cumin": "spices",
    "chilli powder": "spices",
    "indian spices": "spices",
    "masala": "spices",
    "grated coconut": "coconut",
    "coconut milk": "coconut",
    "shredded coconut": "coconut",
    "basmati rice": "rice",
    "cooked rice": "rice",
    "raw rice": "rice",
    "garlic cloves": "garlic",
    "ginger paste": "ginger",
    "garlic paste": "garlic",
    "bell peppers": "capsicum",
    "bell pepper": "capsicum",
    "scallions": "spring onion",
    "green onion": "spring onion",
    "spinach": "spinach",
    "palak": "spinach",
    "okra": "bhindi",
    "ladyfinger": "bhindi",
    "chickpeas": "chickpeas",
    "chana": "chickpeas",
    "kidney beans": "rajma",
    "lentils": "toor dal",
    "dal": "toor dal",
    "mozzarella": "cheese",
    "cheddar": "cheese",
    "parmesan": "cheese",
}

COMMON_INDIAN_INGREDIENTS: set[str] = {
    "rice",
    "wheat",
    "onion",
    "tomato",
    "potato",
    "carrot",
    "beans",
    "peas",
    "egg",
    "paneer",
    "milk",
    "curd",
    "chicken",
    "fish",
    "coconut",
    "green chilli",
    "garlic",
    "ginger",
    "spices",
    "coriander leaves",
    "curry leaves",
    "mustard seeds",
    "toor dal",
    "urad dal",
    "chana dal",
    "semolina",
    "ghee",
    "spinach",
    "capsicum",
    "chickpeas",
    "rajma",
    "bhindi",
    "cauliflower",
    "lemon",
}


def normalize_ingredient(name: str) -> str:
    """Normalize an ingredient name for consistent matching and deduplication."""
    cleaned = re.sub(r"[^a-z0-9\s-]", " ", name.lower()).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        return ""
    if cleaned in ALIASES:
        return ALIASES[cleaned]
    if cleaned.endswith("es") and cleaned[:-2] in ALIASES:
        return ALIASES[cleaned[:-2]]
    if cleaned.endswith("s") and cleaned[:-1] in ALIASES:
        return ALIASES[cleaned[:-1]]
    if cleaned.endswith("s") and len(cleaned) > 3 and not cleaned.endswith(("ss", "peas", "beans", "leaves", "seeds", "spices", "oats")):
        singular = cleaned[:-1]
        if singular in COMMON_INDIAN_INGREDIENTS:
            return singular
    return cleaned
