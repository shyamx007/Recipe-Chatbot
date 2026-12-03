"""SQLite database connection, schema management, and helper utilities."""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Optional

from config import Config


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with foreign keys enabled."""
    path = db_path or Config.DATABASE_PATH
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session(db_path: Optional[str] = None) -> Generator[sqlite3.Connection, None, None]:
    """Provide a transactional SQLite connection context."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL DEFAULT 'Home Chef',
    email TEXT UNIQUE,
    dietary_preference TEXT NOT NULL DEFAULT 'all'
        CHECK(dietary_preference IN ('all', 'vegetarian', 'vegan', 'egg', 'non-vegetarian', 'gluten-free')),
    allergies_json TEXT NOT NULL DEFAULT '[]',
    preferred_cuisines_json TEXT NOT NULL DEFAULT '[]',
    dark_mode INTEGER NOT NULL DEFAULT 0 CHECK(dark_mode IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    image_url TEXT NOT NULL,
    cuisine TEXT NOT NULL,
    dietary_category TEXT NOT NULL
        CHECK(dietary_category IN ('vegetarian', 'vegan', 'egg', 'non-vegetarian')),
    is_gluten_free INTEGER NOT NULL DEFAULT 0 CHECK(is_gluten_free IN (0, 1)),
    prep_time_minutes INTEGER NOT NULL CHECK(prep_time_minutes >= 0),
    cook_time_minutes INTEGER NOT NULL CHECK(cook_time_minutes >= 0),
    total_time_minutes INTEGER NOT NULL CHECK(total_time_minutes >= 0),
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
    servings INTEGER NOT NULL DEFAULT 2 CHECK(servings >= 1),
    instructions_json TEXT NOT NULL,
    cooking_tips_json TEXT NOT NULL DEFAULT '[]',
    allergens_json TEXT NOT NULL DEFAULT '[]',
    calories INTEGER NOT NULL DEFAULT 300 CHECK(calories >= 0),
    is_popular INTEGER NOT NULL DEFAULT 0 CHECK(is_popular IN (0, 1)),
    is_ai_generated INTEGER NOT NULL DEFAULT 0 CHECK(is_ai_generated IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    normalized_name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'Pantry',
    is_common_indian INTEGER NOT NULL DEFAULT 0 CHECK(is_common_indian IN (0, 1)),
    default_unit TEXT NOT NULL DEFAULT 'unit'
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id INTEGER NOT NULL,
    ingredient_id INTEGER NOT NULL,
    quantity TEXT NOT NULL,
    is_optional INTEGER NOT NULL DEFAULT 0 CHECK(is_optional IN (0, 1)),
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    FOREIGN KEY (ingredient_id) REFERENCES ingredients(id) ON DELETE CASCADE,
    UNIQUE(recipe_id, ingredient_id)
);

CREATE TABLE IF NOT EXISTS favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    recipe_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    UNIQUE(user_id, recipe_id)
);

CREATE TABLE IF NOT EXISTS shopping_lists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    name TEXT NOT NULL DEFAULT 'My Kitchen Shopping List',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS shopping_list (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    list_id INTEGER NOT NULL DEFAULT 1,
    ingredient_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,
    quantity TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'Groceries',
    recipe_id INTEGER,
    is_purchased INTEGER NOT NULL DEFAULT 0 CHECK(is_purchased IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (list_id) REFERENCES shopping_lists(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE SET NULL,
    UNIQUE(user_id, normalized_name)
);

CREATE TABLE IF NOT EXISTS search_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    query TEXT NOT NULL DEFAULT '',
    ingredients_json TEXT NOT NULL DEFAULT '[]',
    dietary_filter TEXT NOT NULL DEFAULT 'all',
    cuisine_filter TEXT NOT NULL DEFAULT 'all',
    result_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recipe_ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    recipe_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
    review TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    UNIQUE(user_id, recipe_id)
);

CREATE TABLE IF NOT EXISTS recently_viewed (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL DEFAULT 1,
    recipe_id INTEGER NOT NULL,
    viewed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE,
    UNIQUE(user_id, recipe_id)
);

CREATE INDEX IF NOT EXISTS idx_recipes_cuisine ON recipes(cuisine);
CREATE INDEX IF NOT EXISTS idx_recipes_dietary ON recipes(dietary_category);
CREATE INDEX IF NOT EXISTS idx_ingredients_normalized ON ingredients(normalized_name);
CREATE INDEX IF NOT EXISTS idx_recipe_ingredients_recipe ON recipe_ingredients(recipe_id);
CREATE INDEX IF NOT EXISTS idx_recipe_ingredients_ing ON recipe_ingredients(ingredient_id);
CREATE INDEX IF NOT EXISTS idx_recently_viewed_time ON recently_viewed(user_id, viewed_at DESC);
"""


def init_db(db_path: Optional[str] = None) -> None:
    """Initialize all database tables, constraints, and default user profile."""
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        # Safely migrate existing recipes tables if image_url was ever missing
        recipe_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(recipes)").fetchall()
        }
        if "image_url" not in recipe_cols:
            conn.execute(
                "ALTER TABLE recipes ADD COLUMN image_url TEXT NOT NULL DEFAULT '/images/dishes/biryani.svg'"
            )

        # Safely migrate existing shopping_list tables that predate list_id
        cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(shopping_list)").fetchall()
        }
        if "list_id" not in cols:
            conn.execute(
                "ALTER TABLE shopping_list ADD COLUMN list_id INTEGER NOT NULL DEFAULT 1"
            )
        conn.execute(
            """
            INSERT OR IGNORE INTO users (id, name, email, dietary_preference, allergies_json, preferred_cuisines_json, dark_mode)
            VALUES (1, 'Home Chef', 'chef@recipebot.local', 'all', '[]', '["South Indian", "North Indian"]', 0)
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO shopping_lists (id, user_id, name)
            VALUES (1, 1, 'My Kitchen Shopping List')
            """
        )


def serialize_recipe_row(conn: sqlite3.Connection, row: sqlite3.Row, user_id: int = 1) -> dict[str, Any]:
    """Convert a recipe database row into a rich API dictionary."""
    recipe_id = row["id"]

    ing_rows = conn.execute(
        """
        SELECT i.id, i.name, i.normalized_name, i.category, i.is_common_indian,
               ri.quantity, ri.is_optional
        FROM recipe_ingredients ri
        JOIN ingredients i ON i.id = ri.ingredient_id
        WHERE ri.recipe_id = ?
        ORDER BY ri.is_optional ASC, i.name ASC
        """,
        (recipe_id,),
    ).fetchall()

    rating_row = conn.execute(
        """
        SELECT COALESCE(AVG(rating), 0) AS avg_rating, COUNT(*) AS rating_count
        FROM recipe_ratings
        WHERE recipe_id = ?
        """,
        (recipe_id,),
    ).fetchone()

    user_rating_row = conn.execute(
        """
        SELECT rating, review FROM recipe_ratings
        WHERE recipe_id = ? AND user_id = ?
        """,
        (recipe_id, user_id),
    ).fetchone()

    fav_row = conn.execute(
        "SELECT 1 FROM favorites WHERE recipe_id = ? AND user_id = ?",
        (recipe_id, user_id),
    ).fetchone()

    return {
        "id": recipe_id,
        "title": row["title"],
        "description": row["description"],
        "image_url": row["image_url"],
        "cuisine": row["cuisine"],
        "dietary_category": row["dietary_category"],
        "is_gluten_free": bool(row["is_gluten_free"]),
        "prep_time_minutes": row["prep_time_minutes"],
        "cook_time_minutes": row["cook_time_minutes"],
        "total_time_minutes": row["total_time_minutes"],
        "difficulty": row["difficulty"],
        "servings": row["servings"],
        "instructions": json.loads(row["instructions_json"]),
        "cooking_tips": json.loads(row["cooking_tips_json"]),
        "allergens": json.loads(row["allergens_json"]),
        "calories": row["calories"],
        "is_popular": bool(row["is_popular"]),
        "is_ai_generated": bool(row["is_ai_generated"]),
        "created_at": row["created_at"],
        "is_favorite": fav_row is not None,
        "average_rating": round(float(rating_row["avg_rating"]), 1) if rating_row else 0.0,
        "rating_count": int(rating_row["rating_count"]) if rating_row else 0,
        "user_rating": int(user_rating_row["rating"]) if user_rating_row else None,
        "user_review": user_rating_row["review"] if user_rating_row else "",
        "ingredients": [
            {
                "id": ing["id"],
                "name": ing["name"],
                "normalized_name": ing["normalized_name"],
                "category": ing["category"],
                "is_common_indian": bool(ing["is_common_indian"]),
                "quantity": ing["quantity"],
                "is_optional": bool(ing["is_optional"]),
            }
            for ing in ing_rows
        ],
    }
