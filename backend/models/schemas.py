"""Pydantic schemas for request validation and strict AI JSON validation."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class SuggestRequest(BaseModel):
    """Input schema for database-backed ingredient matching."""

    ingredients: list[str] = Field(default_factory=list, max_length=60)
    dietary_preference: str = Field(default="all")
    allergies: list[str] = Field(default_factory=list, max_length=25)
    cuisine: str = Field(default="all")
    max_prep_time: Optional[int] = Field(default=None, ge=1, le=600)
    search_query: str = Field(default="", max_length=120)
    limit: int = Field(default=30, ge=1, le=100)

    @field_validator("dietary_preference")
    @classmethod
    def validate_diet(cls, value: str) -> str:
        allowed = {"all", "vegetarian", "vegan", "egg", "non-vegetarian", "gluten-free"}
        v = value.strip().lower()
        if v not in allowed:
            raise ValueError(f"dietary_preference must be one of {sorted(allowed)}")
        return v


class AIRecipeRequest(BaseModel):
    """Input schema for Gemini AI recipe generation."""

    ingredients: list[str] = Field(..., min_length=1, max_length=40)
    style: Literal["standard", "indian", "quick", "healthy", "alternative", "substitution"] = "standard"
    cuisine: str = Field(default="any", max_length=50)
    dietary_preference: str = Field(default="all", max_length=30)
    allergies: list[str] = Field(default_factory=list, max_length=20)
    servings: int = Field(default=2, ge=1, le=20)
    substitution_query: str = Field(default="", max_length=200)
    previous_titles: list[str] = Field(default_factory=list, max_length=10)


class AIIngredientItem(BaseModel):
    """Validated ingredient line item from Gemini output."""

    name: str = Field(..., min_length=1, max_length=100)
    quantity: str = Field(..., min_length=1, max_length=80)
    available: bool = True


class AIIngredientGeminiItem(BaseModel):
    """Gemini-compatible schema (no default values allowed in response_schema)."""

    name: str
    quantity: str
    available: bool


class AIRecipeGeminiSchema(BaseModel):
    """Gemini response_schema without Pydantic default values."""

    title: str
    description: str
    cuisine: str
    dietary_category: Literal["vegetarian", "vegan", "egg", "non-vegetarian"]
    prep_time_minutes: int
    cook_time_minutes: int
    difficulty: Literal["Easy", "Medium", "Hard"]
    servings: int
    ingredients: list[AIIngredientGeminiItem]
    missing_ingredients: list[str]
    instructions: list[str]
    cooking_tips: list[str]
    substitutions: list[str]


class AIRecipeResponse(BaseModel):
    """Strict schema for validating AI-generated recipe JSON before display."""

    title: str = Field(..., min_length=2, max_length=140)
    description: str = Field(..., min_length=10, max_length=600)
    cuisine: str = Field(..., min_length=2, max_length=60)
    dietary_category: Literal["vegetarian", "vegan", "egg", "non-vegetarian"]
    prep_time_minutes: int = Field(..., ge=0, le=300)
    cook_time_minutes: int = Field(..., ge=0, le=300)
    difficulty: Literal["Easy", "Medium", "Hard"]
    servings: int = Field(..., ge=1, le=20)
    ingredients: list[AIIngredientItem] = Field(..., min_length=2, max_length=40)
    missing_ingredients: list[str] = Field(default_factory=list)
    instructions: list[str] = Field(..., min_length=2, max_length=30)
    cooking_tips: list[str] = Field(default_factory=list)
    substitutions: list[str] = Field(default_factory=list)
    image_url: Optional[str] = Field(default=None, max_length=500)
    image_attribution: Optional[str] = Field(default=None, max_length=300)


class ChatMessage(BaseModel):
    """Single message in chatbot conversation history."""

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=16000)

    @field_validator("content")
    @classmethod
    def validate_non_blank_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Chat message content cannot be blank")
        return cleaned


class RecipeChatContext(BaseModel):
    """Optional active recipe & step context sent from Guided Cooking Mode."""

    recipe_title: str = Field(..., min_length=1, max_length=160)
    cuisine: str = Field(default="", max_length=60)
    current_step_number: int = Field(default=1, ge=1, le=100)
    total_steps: int = Field(default=1, ge=1, le=100)
    current_step_text: str = Field(default="", max_length=1500)
    ingredients: list[str] = Field(default_factory=list, max_length=50)


class ChatRequest(BaseModel):
    """Input schema for AI cooking chatbot."""

    message: str = Field(..., min_length=1, max_length=1500)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
    dietary_preference: str = Field(default="all", max_length=30)
    allergies: list[str] = Field(default_factory=list, max_length=20)
    available_ingredients: list[str] = Field(default_factory=list, max_length=40)
    recipe_context: Optional[RecipeChatContext] = None

    @field_validator("message")
    @classmethod
    def validate_non_blank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty")
        return cleaned


class FavoriteRequest(BaseModel):
    """Input schema for saving a favorite recipe."""

    recipe_id: int = Field(..., ge=1)


class ShoppingItemRequest(BaseModel):
    """Input schema for adding one or multiple items to shopping list."""

    ingredient_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    quantity: str = Field(default="", max_length=60)
    category: str = Field(default="Groceries", max_length=50)
    recipe_id: Optional[int] = Field(default=None, ge=1)
    items: Optional[list[dict]] = Field(default=None, max_length=100)


class ShoppingItemUpdateRequest(BaseModel):
    """Input schema for toggling purchased state or updating quantity."""

    is_purchased: Optional[bool] = None
    quantity: Optional[str] = Field(default=None, max_length=60)


class RatingRequest(BaseModel):
    """Input schema for submitting a recipe rating."""

    rating: int = Field(..., ge=1, le=5)
    review: str = Field(default="", max_length=500)


class UserProfileUpdateRequest(BaseModel):
    """Input schema for updating user preferences."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    dietary_preference: Optional[str] = None
    allergies: Optional[list[str]] = Field(default=None, max_length=25)
    preferred_cuisines: Optional[list[str]] = Field(default=None, max_length=15)
    dark_mode: Optional[bool] = None

    @field_validator("dietary_preference")
    @classmethod
    def validate_diet(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        allowed = {"all", "vegetarian", "vegan", "egg", "non-vegetarian", "gluten-free"}
        v = value.strip().lower()
        if v not in allowed:
            raise ValueError(f"dietary_preference must be one of {sorted(allowed)}")
        return v


class IngredientCompareRequest(BaseModel):
    """Input schema for comparing a recipe's ingredients against kitchen inventory."""

    available_ingredients: list[str] = Field(default_factory=list, max_length=80)


class RecipeAdaptRequest(BaseModel):
    """Input schema for adapting a recipe when user skips missing ingredients."""

    available_ingredients: list[str] = Field(default_factory=list, max_length=80)


class CookingProgressUpdateRequest(BaseModel):
    """Input schema for persisting step-by-step guided cooking progress."""

    current_step: int = Field(default=0, ge=0, le=100)
    completed_steps: list[int] = Field(default_factory=list, max_length=100)
    is_completed: bool = False
