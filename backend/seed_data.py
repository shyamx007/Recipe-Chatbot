"""Database seeding with 55 realistic, complete recipes across 6 cuisines."""

import json
from pathlib import Path
from typing import Any, Optional

from database import db_session, init_db
from services.normalizer import COMMON_INDIAN_INGREDIENTS, normalize_ingredient

IMAGE_MANIFEST_PATH = Path(__file__).resolve().parent / "image_manifest.json"


def _load_image_manifest() -> dict[str, dict[str, Any]]:
    if not IMAGE_MANIFEST_PATH.exists():
        return {}
    try:
        return json.loads(IMAGE_MANIFEST_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _r(
    title: str,
    description: str,
    image: str,
    cuisine: str,
    dietary_category: str,
    is_gluten_free: bool,
    prep: int,
    cook: int,
    difficulty: str,
    servings: int,
    calories: int,
    is_popular: bool,
    allergens: list[str],
    ingredients: list[tuple[str, str, str, bool]],
    instructions: list[str],
    tips: list[str],
) -> dict[str, Any]:
    return {
        "title": title,
        "description": description,
        "image_url": f"/images/dishes/{image}",
        "cuisine": cuisine,
        "dietary_category": dietary_category,
        "is_gluten_free": is_gluten_free,
        "prep_time_minutes": prep,
        "cook_time_minutes": cook,
        "total_time_minutes": prep + cook,
        "difficulty": difficulty,
        "servings": servings,
        "calories": calories,
        "is_popular": is_popular,
        "allergens": allergens,
        "ingredients": ingredients,
        "instructions": instructions,
        "cooking_tips": tips,
    }


SEED_RECIPES: list[dict[str, Any]] = [
    # ==================== SOUTH INDIAN (14) ====================
    _r(
        "Classic Masala Dosa",
        "Crispy fermented rice and lentil crepes filled with spiced mashed potatoes and onions, served hot.",
        "dosa.svg", "South Indian", "vegan", True, 20, 20, "Medium", 4, 340, True, [],
        [
            ("Rice", "2 cups", "Grains", False),
            ("Urad Dal", "1/2 cup", "Lentils", False),
            ("Potato", "3 medium, boiled and mashed", "Vegetables", False),
            ("Onion", "2 medium, thinly sliced", "Vegetables", False),
            ("Green Chilli", "2, finely chopped", "Vegetables", False),
            ("Ginger", "1 inch, grated", "Spices & Aromatics", False),
            ("Curry Leaves", "10 leaves", "Spices & Aromatics", False),
            ("Mustard Seeds", "1 tsp", "Spices & Aromatics", False),
            ("Spices", "1/2 tsp turmeric & salt", "Spices & Aromatics", False),
            ("Oil", "3 tbsp", "Pantry", False),
        ],
        [
            "Soak rice and urad dal for 5 hours, grind to a smooth batter, and ferment overnight with salt.",
            "Heat 1 tbsp oil in a pan, splutter mustard seeds, then add curry leaves, ginger, green chilli, and sliced onions.",
            "Saute until onions turn translucent, add turmeric and mashed potatoes, mix well, and cook for 3 minutes.",
            "Heat a flat tawa, pour a ladle of batter, and spread thinly in circular motions.",
            "Drizzle oil around the edges until golden crisp, place potato masala in the center, and fold.",
        ],
        [
            "Ensure the tawa is medium-hot and wipe with a damp cloth between dosas for even crispness.",
            "Adding 1 tbsp chana dal to the soaking rice gives a rich golden brown crust.",
        ],
    ),
    _r(
        "Soft Idli with Sambar",
        "Fluffy steamed rice-lentil cakes paired with aromatic South Indian vegetable lentil stew.",
        "idli.svg", "South Indian", "vegan", True, 15, 25, "Easy", 4, 280, True, [],
        [
            ("Rice", "2 cups idli rice", "Grains", False),
            ("Urad Dal", "1/2 cup", "Lentils", False),
            ("Toor Dal", "1/2 cup", "Lentils", False),
            ("Tomato", "2 medium, chopped", "Vegetables", False),
            ("Onion", "1 medium, sliced", "Vegetables", False),
            ("Carrot", "1 medium, diced", "Vegetables", False),
            ("Beans", "8 French beans, chopped", "Vegetables", False),
            ("Curry Leaves", "8 leaves", "Spices & Aromatics", False),
            ("Mustard Seeds", "1 tsp", "Spices & Aromatics", False),
            ("Spices", "2 tsp sambar powder & turmeric", "Spices & Aromatics", False),
        ],
        [
            "Pour fermented idli batter into greased idli moulds and steam for 10 to 12 minutes until a toothpick comes out clean.",
            "Pressure cook toor dal with turmeric until soft and mash smoothly.",
            "Boil chopped carrot, beans, onion, and tomato with sambar powder and salt for 10 minutes.",
            "Combine mashed dal with the cooked vegetables and simmer for 5 minutes.",
            "Temper mustard seeds and curry leaves in oil, pour over sambar, and serve with warm idlis.",
        ],
        [
            "Let steamed idlis rest for 2 minutes before unmoulding with a wet spoon.",
            "Add a small piece of tamarind extract for authentic tangy sambar depth.",
        ],
    ),
    _r(
        "South Indian Lemon Rice",
        "Fragrant tempered rice tossed with fresh lemon juice, roasted peanuts, curry leaves, and turmeric.",
        "rice_dish.svg", "South Indian", "vegan", True, 10, 15, "Easy", 2, 310, True, ["nuts"],
        [
            ("Rice", "2 cups cooked", "Grains", False),
            ("Lemon", "2 tbsp fresh juice", "Produce", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Ginger", "1 tsp finely chopped", "Spices & Aromatics", False),
            ("Curry Leaves", "10 leaves", "Spices & Aromatics", False),
            ("Mustard Seeds", "1 tsp", "Spices & Aromatics", False),
            ("Chana Dal", "1 tbsp", "Lentils", False),
            ("Peanuts", "2 tbsp", "Nuts & Seeds", True),
            ("Spices", "1/2 tsp turmeric & hing", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Spread cooked rice on a wide plate to cool slightly so grains remain separate.",
            "Heat oil in a wok, add mustard seeds, chana dal, and peanuts, roasting until golden.",
            "Add slit green chillies, ginger, curry leaves, and turmeric; saute for 30 seconds.",
            "Switch off the heat, add cooled rice and salt, and drizzle fresh lemon juice.",
            "Toss gently until evenly coated in bright yellow.",
        ],
        [
            "Always add lemon juice off the heat to avoid bitterness.",
            "Works wonderfully with leftover steamed rice.",
        ],
    ),
    _r(
        "Comforting Curd Rice",
        "Creamy, cooling South Indian yogurt rice finished with a crisp mustard and ginger tempering.",
        "rice_dish.svg", "South Indian", "vegetarian", True, 10, 10, "Easy", 2, 260, False, ["dairy"],
        [
            ("Rice", "1.5 cups soft cooked", "Grains", False),
            ("Curd", "1.5 cups fresh", "Dairy", False),
            ("Milk", "1/4 cup", "Dairy", False),
            ("Green Chilli", "1, finely chopped", "Vegetables", False),
            ("Ginger", "1/2 tsp grated", "Spices & Aromatics", False),
            ("Curry Leaves", "8 leaves", "Spices & Aromatics", False),
            ("Mustard Seeds", "1 tsp", "Spices & Aromatics", False),
            ("Carrot", "2 tbsp grated", "Vegetables", True),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
        ],
        [
            "Mash warm cooked rice gently with a spoon and let it cool to room temperature.",
            "Whisk curd and milk together, then fold into the rice with salt until creamy.",
            "Heat 1 tbsp oil in a small pan; pop mustard seeds, add green chilli, ginger, and curry leaves.",
            "Pour tempering over the curd rice and fold in grated carrot and chopped coriander.",
        ],
        [
            "Adding a splash of milk keeps curd rice from turning sour even after hours.",
            "Top with pomegranate arils for festive crunch.",
        ],
    ),
    _r(
        "Ghee Ven Pongal",
        "Savory melt-in-the-mouth rice and moong dal porridge infused with black pepper, cumin, and ghee.",
        "breakfast.svg", "South Indian", "vegetarian", True, 10, 20, "Easy", 3, 380, False, ["dairy", "nuts"],
        [
            ("Rice", "1 cup", "Grains", False),
            ("Moong Dal", "1/2 cup", "Lentils", False),
            ("Ghee", "3 tbsp", "Dairy", False),
            ("Ginger", "1 tsp finely chopped", "Spices & Aromatics", False),
            ("Green Chilli", "1, slit", "Vegetables", False),
            ("Curry Leaves", "10 leaves", "Spices & Aromatics", False),
            ("Spices", "1 tsp cumin & 1 tsp crushed black pepper", "Spices & Aromatics", False),
            ("Cashews", "10 halves", "Nuts & Seeds", True),
        ],
        [
            "Dry roast moong dal for 2 minutes until fragrant, rinse with rice, and pressure cook with 4.5 cups water until mushy.",
            "Mash the cooked rice and dal lightly while hot and season with salt.",
            "Heat ghee in a pan and fry cashews until golden.",
            "Add cumin, crushed black pepper, ginger, green chilli, and curry leaves; let crackle.",
            "Pour the aromatic ghee tempering over the pongal and mix thoroughly.",
        ],
        [
            "Coarsely crushed black peppercorns give much better aroma than fine powder.",
            "Serve immediately with coconut chutney and sambar.",
        ],
    ),
    _r(
        "Vegetable Rava Upma",
        "Quick and wholesome roasted semolina breakfast cooked with mixed vegetables and curry leaves.",
        "breakfast.svg", "South Indian", "vegetarian", False, 10, 15, "Easy", 2, 290, True, ["gluten"],
        [
            ("Semolina", "1 cup rava", "Grains", False),
            ("Onion", "1 medium, chopped", "Vegetables", False),
            ("Carrot", "1/2 cup finely diced", "Vegetables", False),
            ("Peas", "1/4 cup", "Vegetables", False),
            ("Beans", "6, finely chopped", "Vegetables", False),
            ("Green Chilli", "2, chopped", "Vegetables", False),
            ("Ginger", "1 tsp grated", "Spices & Aromatics", False),
            ("Mustard Seeds", "1 tsp", "Spices & Aromatics", False),
            ("Curry Leaves", "8 leaves", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Dry roast semolina on low flame for 4 minutes until aromatic and set aside.",
            "Heat oil in a pan, crackle mustard seeds, and saute curry leaves, ginger, green chilli, and onions.",
            "Add carrot, beans, and peas; stir-fry for 3 minutes.",
            "Pour 2.5 cups water with salt and bring to a rolling boil.",
            "Slowly stream in roasted rava while stirring continuously to prevent lumps; cover and steam for 3 minutes.",
        ],
        [
            "Always stir continuously while adding rava to boiling water for fluffy texture.",
            "Finish with 1 tsp ghee and a squeeze of lemon.",
        ],
    ),
    _r(
        "Crispy Medu Vada",
        "Golden crunchy savory urad dal doughnuts flavored with peppercorns, ginger, and curry leaves.",
        "idli.svg", "South Indian", "vegan", True, 20, 20, "Medium", 4, 320, False, [],
        [
            ("Urad Dal", "1 cup", "Lentils", False),
            ("Onion", "1 small, finely chopped", "Vegetables", False),
            ("Green Chilli", "2, finely chopped", "Vegetables", False),
            ("Ginger", "1 tsp minced", "Spices & Aromatics", False),
            ("Curry Leaves", "8, chopped", "Spices & Aromatics", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
            ("Spices", "1 tsp black pepper & salt", "Spices & Aromatics", False),
            ("Oil", "for deep frying", "Pantry", False),
        ],
        [
            "Soak urad dal for 4 hours, drain completely, and grind with minimal ice-cold water to a thick airy batter.",
            "Whisk the batter by hand for 3 minutes so it turns light and fluffy.",
            "Fold in onion, green chilli, ginger, curry leaves, coriander, pepper, and salt.",
            "Wet your palms, shape a portion into a ball, press a hole in the center, and slide into medium-hot oil.",
            "Fry turning occasionally until crisp and golden brown on both sides.",
        ],
        [
            "Test batter readiness by dropping a pea-sized bit in water; if it floats, your vadas will be fluffy.",
            "Keep a bowl of water handy to wet fingers before shaping each vada.",
        ],
    ),
    _r(
        "Chettinad Chicken Curry",
        "Fiery and aromatic Tamil-style chicken curry made with freshly roasted spices and coconut.",
        "chicken_curry.svg", "South Indian", "non-vegetarian", True, 20, 35, "Medium", 4, 460, True, [],
        [
            ("Chicken", "500g bone-in or boneless pieces", "Protein", False),
            ("Onion", "2 large, finely chopped", "Vegetables", False),
            ("Tomato", "2 medium, chopped", "Vegetables", False),
            ("Coconut", "1/2 cup grated", "Produce", False),
            ("Garlic", "6 cloves", "Spices & Aromatics", False),
            ("Ginger", "1.5 inch piece", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Curry Leaves", "12 leaves", "Spices & Aromatics", False),
            ("Spices", "2 tbsp Chettinad masala, fennel, turmeric", "Spices & Aromatics", False),
            ("Oil", "3 tbsp", "Pantry", False),
        ],
        [
            "Dry roast coconut with fennel and spices for 2 minutes, then grind with garlic and ginger into a smooth paste.",
            "Heat oil in a heavy pan, add curry leaves and onions, and saute until deep golden brown.",
            "Add tomatoes and cook until soft and oil separates.",
            "Add chicken pieces and the ground Chettinad coconut paste; sear for 5 minutes.",
            "Pour 1 cup warm water, cover, and simmer for 20 minutes until chicken is tender and gravy thickens.",
        ],
        [
            "Browning the onions thoroughly gives Chettinad curry its signature deep color.",
            "Pairs best with flaky parotta, dosa, or steamed rice.",
        ],
    ),
    _r(
        "Kerala Coconut Fish Curry",
        "Tangy coastal fish curry simmered in creamy coconut milk, curry leaves, ginger, and spices.",
        "fish_curry.svg", "South Indian", "non-vegetarian", True, 15, 20, "Medium", 3, 390, True, ["fish"],
        [
            ("Fish", "450g firm white fish steaks", "Protein", False),
            ("Coconut", "1 cup thick coconut milk", "Produce", False),
            ("Onion", "1 large, thinly sliced", "Vegetables", False),
            ("Tomato", "1 large, chopped", "Vegetables", False),
            ("Ginger", "1 inch, julienned", "Spices & Aromatics", False),
            ("Garlic", "5 cloves, crushed", "Spices & Aromatics", False),
            ("Green Chilli", "3, slit", "Vegetables", False),
            ("Curry Leaves", "12 leaves", "Spices & Aromatics", False),
            ("Spices", "1 tsp turmeric, 1 tsp chilli powder, coriander", "Spices & Aromatics", False),
            ("Oil", "2 tbsp coconut oil", "Pantry", False),
        ],
        [
            "Heat coconut oil in an earthen pot or wide pan; saute curry leaves, ginger, garlic, green chillies, and sliced onions.",
            "Add turmeric, chilli, and coriander spices and stir on low heat for 1 minute.",
            "Add tomatoes and 1/2 cup water; simmer until tomatoes break down.",
            "Gently slide in fish pieces, pour coconut milk, and swirl the pan instead of stirring aggressively.",
            "Simmer gently for 8 to 10 minutes until fish is cooked through and finish with fresh curry leaves.",
        ],
        [
            "Swirl the pan gently rather than using a spoon so fish fillets do not break.",
            "Tastes even better after resting 2 hours as flavors meld.",
        ],
    ),
    _r(
        "Karnataka Bisi Bele Bath",
        "Rich, comforting one-pot hot lentil rice loaded with mixed vegetables, tamarind, and spices.",
        "rice_dish.svg", "South Indian", "vegetarian", True, 15, 30, "Medium", 4, 410, False, ["dairy", "nuts"],
        [
            ("Rice", "1 cup", "Grains", False),
            ("Toor Dal", "1/2 cup", "Lentils", False),
            ("Carrot", "1 diced", "Vegetables", False),
            ("Beans", "8 chopped", "Vegetables", False),
            ("Peas", "1/3 cup", "Vegetables", False),
            ("Potato", "1 medium, cubed", "Vegetables", False),
            ("Onion", "1 chopped", "Vegetables", False),
            ("Tomato", "1 chopped", "Vegetables", False),
            ("Spices", "2 tbsp bisi bele bath powder & turmeric", "Spices & Aromatics", False),
            ("Ghee", "2 tbsp", "Dairy", False),
        ],
        [
            "Pressure cook rice and toor dal together with 4.5 cups water until very soft.",
            "Boil carrot, beans, peas, potato, onion, and tomato in salted water until tender.",
            "Stir bisi bele bath masala and tamarind extract into the vegetables and simmer 5 minutes.",
            "Fold the cooked rice-dal mixture into the vegetable gravy, adjusting water for a porridge-like consistency.",
            "Temper mustard seeds, curry leaves, and cashews in ghee and pour over the dish.",
        ],
        [
            "Bisi bele bath thickens as it cools, so keep it slightly runny off the stove.",
            "Serve hot with crisp boondi or potato chips.",
        ],
    ),
    _r(
        "Vegetable Uttapam",
        "Thick, fluffy savory dosa pancakes topped with crunchy onions, tomatoes, carrots, and chillies.",
        "dosa.svg", "South Indian", "vegan", True, 10, 15, "Easy", 2, 295, False, [],
        [
            ("Rice", "1.5 cups batter equivalent", "Grains", False),
            ("Urad Dal", "1/2 cup batter equivalent", "Lentils", False),
            ("Onion", "1 medium, finely chopped", "Vegetables", False),
            ("Tomato", "1 medium, finely chopped", "Vegetables", False),
            ("Carrot", "1/2 cup grated", "Vegetables", False),
            ("Green Chilli", "1, finely minced", "Vegetables", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Mix chopped onion, tomato, grated carrot, green chilli, and coriander in a bowl.",
            "Heat a greased griddle, pour a thick ladle of dosa/uttapam batter, and spread lightly.",
            "Scatter the vegetable topping generously over the wet surface and press gently with a spatula.",
            "Drizzle oil around the edges, cover, and cook 3 minutes until bottom is golden.",
            "Flip carefully and cook another 2 minutes until vegetables lightly caramelize.",
        ],
        [
            "Using slightly thicker batter yields a soft spongy center with crisp edges.",
            "Great way to use slightly sour fermented batter.",
        ],
    ),
    _r(
        "Kerala Egg Roast (Mutta Roast)",
        "Hard-boiled eggs simmered in a caramelized onion, tomato, ginger, and black pepper masala.",
        "egg_dish.svg", "South Indian", "egg", True, 15, 20, "Easy", 3, 330, True, ["egg"],
        [
            ("Egg", "4 large, hard-boiled and peeled", "Protein", False),
            ("Onion", "3 medium, thinly sliced", "Vegetables", False),
            ("Tomato", "2 medium, chopped", "Vegetables", False),
            ("Ginger", "1 inch, finely chopped", "Spices & Aromatics", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Curry Leaves", "10 leaves", "Spices & Aromatics", False),
            ("Spices", "1 tsp chilli powder, 1/2 tsp pepper, turmeric", "Spices & Aromatics", False),
            ("Oil", "2 tbsp coconut oil", "Pantry", False),
        ],
        [
            "Make shallow slits on boiled eggs and lightly sear them in 1 tsp oil with a pinch of turmeric.",
            "In the same pan, saute sliced onions slowly in coconut oil with salt until deep caramelized brown.",
            "Add ginger, garlic, green chillies, and curry leaves; saute 2 minutes.",
            "Add tomatoes and spices and cook until a thick glossy masala forms.",
            "Toss the seared eggs in the masala for 3 minutes to coat well and serve with appam or chapati.",
        ],
        [
            "Slow-caramelizing the onions for 10 minutes is the secret to authentic sweet-spicy Kerala roast.",
        ],
    ),
    _r(
        "Crispy Onion Rava Dosa",
        "Instant lacy semolina and rice flour crepes packed with cumin, pepper, onions, and green chillies.",
        "dosa.svg", "South Indian", "vegan", False, 15, 15, "Medium", 3, 305, False, ["gluten"],
        [
            ("Semolina", "1/2 cup rava", "Grains", False),
            ("Rice", "1/2 cup rice flour", "Grains", False),
            ("All-Purpose Flour", "1/4 cup", "Grains", False),
            ("Onion", "1 large, finely chopped", "Vegetables", False),
            ("Green Chilli", "2, finely chopped", "Vegetables", False),
            ("Ginger", "1 tsp grated", "Spices & Aromatics", False),
            ("Curry Leaves", "8, finely torn", "Spices & Aromatics", False),
            ("Spices", "1 tsp cumin & crushed pepper", "Spices & Aromatics", False),
            ("Oil", "3 tbsp", "Pantry", False),
        ],
        [
            "Whisk semolina, rice flour, all-purpose flour, salt, and 2.5 cups water into a thin buttermilk-like batter; rest 15 minutes.",
            "Stir in chopped onions, green chillies, ginger, curry leaves, cumin, and black pepper.",
            "Heat a non-stick or cast-iron tawa until very hot and sprinkle onion bits across it.",
            "Pour batter from a height around the pan to create lacy holes rather than spreading with a ladle.",
            "Drizzle oil and cook on medium-low until crisp golden brown.",
        ],
        [
            "Stir the batter right before every pour because flour settles at the bottom.",
        ],
    ),
    _r(
        "Traditional Kerala Avial",
        "Wholesome medley of vegetables simmered in a fresh coconut, cumin, and green chilli paste finished with curd.",
        "dal.svg", "South Indian", "vegetarian", True, 20, 20, "Easy", 4, 240, False, ["dairy"],
        [
            ("Carrot", "1, cut into batons", "Vegetables", False),
            ("Beans", "10, cut into 2-inch pieces", "Vegetables", False),
            ("Potato", "1 medium, cut into batons", "Vegetables", False),
            ("Coconut", "1 cup freshly grated", "Produce", False),
            ("Curd", "1/2 cup whisked", "Dairy", False),
            ("Green Chilli", "3", "Vegetables", False),
            ("Curry Leaves", "12 leaves", "Spices & Aromatics", False),
            ("Spices", "1 tsp cumin & 1/2 tsp turmeric", "Spices & Aromatics", False),
            ("Oil", "1 tbsp coconut oil", "Pantry", False),
        ],
        [
            "Cook carrot, potato, and beans with turmeric, salt, and minimal water until just tender.",
            "Coarsely grind grated coconut, green chillies, and cumin seeds with very little water.",
            "Fold the coconut paste gently into the cooked vegetables and heat through for 3 minutes.",
            "Remove from heat, stir in whisked curd, fresh curry leaves, and raw coconut oil.",
        ],
        [
            "Never boil after adding curd, or it will curdle.",
        ],
    ),

    # ==================== NORTH INDIAN (14) ====================
    _r(
        "Paneer Butter Masala",
        "Velvety spiced tomato-butter gravy enveloping soft paneer cubes, finished with cream and kasuri methi.",
        "paneer_curry.svg", "North Indian", "vegetarian", True, 15, 25, "Medium", 4, 490, True, ["dairy", "nuts"],
        [
            ("Paneer", "250g cubed", "Dairy", False),
            ("Tomato", "4 large, roughly chopped", "Vegetables", False),
            ("Onion", "1 large, chopped", "Vegetables", False),
            ("Garlic", "5 cloves", "Spices & Aromatics", False),
            ("Ginger", "1 inch piece", "Spices & Aromatics", False),
            ("Ghee", "2 tbsp butter or ghee", "Dairy", False),
            ("Milk", "1/4 cup fresh cream or milk", "Dairy", False),
            ("Cashews", "12 whole", "Nuts & Seeds", False),
            ("Spices", "1 tsp kashmiri chilli, 1 tsp garam masala", "Spices & Aromatics", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
        ],
        [
            "Saute onions, garlic, ginger, tomatoes, and cashews in 1 tbsp butter for 10 minutes until soft.",
            "Cool slightly and blend into a silky smooth puree, then strain for restaurant-style texture.",
            "Melt remaining butter in the pan, add Kashmiri chilli powder and garam masala, and pour in the puree.",
            "Simmer for 8 minutes until rich and glossy, adjusting consistency with a splash of water.",
            "Fold in paneer cubes and cream, simmer 3 minutes, and garnish with coriander.",
        ],
        [
            "Soaking paneer cubes in warm salted water for 10 minutes keeps them pillowy soft.",
        ],
    ),
    _r(
        "Palak Paneer",
        "Vibrant iron-rich spinach puree delicately spiced with garlic and cumin, studded with golden paneer.",
        "paneer_curry.svg", "North Indian", "vegetarian", True, 15, 20, "Easy", 3, 360, True, ["dairy"],
        [
            ("Spinach", "300g fresh palak leaves", "Vegetables", False),
            ("Paneer", "200g cubed", "Dairy", False),
            ("Onion", "1 medium, finely chopped", "Vegetables", False),
            ("Tomato", "1 medium, chopped", "Vegetables", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 inch, grated", "Spices & Aromatics", False),
            ("Green Chilli", "2, chopped", "Vegetables", False),
            ("Curd", "2 tbsp", "Dairy", True),
            ("Spices", "1 tsp cumin & 1/2 tsp garam masala", "Spices & Aromatics", False),
            ("Ghee", "2 tbsp", "Dairy", False),
        ],
        [
            "Blanch spinach leaves in boiling water for 2 minutes, transfer immediately to ice water, and blend with green chillies.",
            "Heat ghee in a pan, crackle cumin, and saute garlic, ginger, and onions until golden.",
            "Add tomatoes and cook until soft, then stir in garam masala.",
            "Pour in the bright green spinach puree and simmer on low for 4 minutes.",
            "Fold in paneer cubes and a swirl of whisked curd or cream before serving.",
        ],
        [
            "Shocking blanched spinach in ice water preserves its vibrant emerald green color.",
        ],
    ),
    _r(
        "Home-Style Dal Tadka",
        "Creamy yellow toor dal finished with a sizzling smoky tempering of garlic, cumin, and dried spices.",
        "dal.svg", "North Indian", "vegan", True, 10, 25, "Easy", 3, 270, True, [],
        [
            ("Toor Dal", "1 cup", "Lentils", False),
            ("Onion", "1 medium, finely chopped", "Vegetables", False),
            ("Tomato", "2 medium, finely chopped", "Vegetables", False),
            ("Garlic", "6 cloves, sliced", "Spices & Aromatics", False),
            ("Ginger", "1 tsp grated", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
            ("Spices", "1 tsp cumin, turmeric, red chilli powder", "Spices & Aromatics", False),
            ("Oil", "2 tbsp oil or ghee", "Pantry", False),
        ],
        [
            "Rinse toor dal and pressure cook with turmeric, salt, and 3 cups water until creamy and soft.",
            "Heat 1 tbsp oil in a pan, saute onions, ginger, and tomatoes until mushy, then add cooked dal.",
            "Simmer dal for 5 minutes until velvety.",
            "In a small tadka pan, heat remaining oil/ghee, crackle cumin, fry sliced garlic until golden, and add red chilli off the heat.",
            "Pour the sizzling tadka over the dal and top with fresh coriander.",
        ],
        [
            "Whisking cooked dal with a wooden churner gives the creamiest texture.",
        ],
    ),
    _r(
        "Aloo Gobi Masala",
        "Classic comforting dry curry of tender potatoes and cauliflower florets tossed with turmeric and cumin.",
        "paneer_curry.svg", "North Indian", "vegan", True, 15, 25, "Easy", 3, 250, False, [],
        [
            ("Potato", "2 medium, cubed", "Vegetables", False),
            ("Cauliflower", "1 small head, cut into florets", "Vegetables", False),
            ("Onion", "1 medium, finely chopped", "Vegetables", False),
            ("Tomato", "2 medium, chopped", "Vegetables", False),
            ("Ginger", "1 inch, julienned", "Spices & Aromatics", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
            ("Spices", "1 tsp cumin, coriander powder, turmeric, garam masala", "Spices & Aromatics", False),
            ("Oil", "2.5 tbsp", "Pantry", False),
        ],
        [
            "Heat oil in a kadai and shallow-fry cauliflower florets and potato cubes for 5 minutes until lightly browned; set aside.",
            "In the same pan, add cumin, onions, garlic, and ginger and saute until translucent.",
            "Add tomatoes and ground spices; cook until oil separates.",
            "Return potatoes and cauliflower to the pan, toss well, cover, and cook on low heat for 12 minutes.",
            "Garnish with garam masala, ginger juliennes, and fresh coriander.",
        ],
        [
            "Cook covered on low heat without extra water so the vegetables stay crisp-tender rather than mushy.",
        ],
    ),
    _r(
        "Punjabi Chana Masala",
        "Hearty chickpeas simmered in a robust spiced onion-tomato gravy with tangy amchur and ginger.",
        "dal.svg", "North Indian", "vegan", True, 15, 25, "Easy", 4, 340, True, [],
        [
            ("Chickpeas", "2 cups boiled chana", "Lentils", False),
            ("Onion", "2 medium, finely chopped", "Vegetables", False),
            ("Tomato", "2 large, pureed", "Vegetables", False),
            ("Ginger", "1 inch, grated", "Spices & Aromatics", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Coriander Leaves", "3 tbsp chopped", "Spices & Aromatics", False),
            ("Spices", "2 tsp chana masala, cumin, turmeric", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Heat oil, crackle cumin seeds, and saute onions until deep golden brown.",
            "Stir in ginger, garlic, green chillies, and cook for 1 minute.",
            "Add tomato puree and spices; cook until thick and fragrant.",
            "Add boiled chickpeas with 1 cup of their cooking liquid and mash a few chickpeas to thicken the gravy.",
            "Simmer for 12 minutes and garnish with fresh coriander and lemon wedges.",
        ],
        [
            "Mashing 2 tbsp of chickpeas right into the gravy creates natural body without heavy cream.",
        ],
    ),
    _r(
        "Rajma Chawal",
        "Slow-simmered red kidney beans in a comforting spiced gravy served with fluffy jeera rice.",
        "dal.svg", "North Indian", "vegan", True, 15, 35, "Easy", 4, 420, True, [],
        [
            ("Rajma", "1.5 cups cooked kidney beans", "Lentils", False),
            ("Rice", "1.5 cups basmati rice", "Grains", False),
            ("Onion", "2 medium, finely chopped", "Vegetables", False),
            ("Tomato", "3 medium, pureed", "Vegetables", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 inch, grated", "Spices & Aromatics", False),
            ("Green Chilli", "1, chopped", "Vegetables", False),
            ("Spices", "1 tsp cumin, garam masala, coriander, chilli", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Cook basmati rice with 1 tsp cumin until light and fluffy.",
            "Heat oil in a pot, saute onions, ginger, garlic, and green chilli until golden.",
            "Pour tomato puree and spices; cook down until masala thickens.",
            "Add tender cooked rajma along with its broth, simmer uncovered for 15 minutes while lightly mashing a few beans.",
            "Serve steaming hot rajma spooned over cumin rice.",
        ],
        [
            "Soak dry rajma overnight for creamy skins that never split during cooking.",
        ],
    ),
    _r(
        "Old Delhi Butter Chicken",
        "Tender tandoori-spiced chicken simmered in a rich, mildly sweet velvety tomato and butter sauce.",
        "chicken_curry.svg", "North Indian", "non-vegetarian", True, 25, 30, "Medium", 4, 520, True, ["dairy", "nuts"],
        [
            ("Chicken", "500g boneless thighs, cubed", "Protein", False),
            ("Curd", "1/2 cup thick yogurt", "Dairy", False),
            ("Tomato", "4 large, chopped", "Vegetables", False),
            ("Onion", "1 medium, chopped", "Vegetables", False),
            ("Garlic", "6 cloves", "Spices & Aromatics", False),
            ("Ginger", "1.5 inch", "Spices & Aromatics", False),
            ("Ghee", "3 tbsp butter", "Dairy", False),
            ("Milk", "1/4 cup cream", "Dairy", False),
            ("Spices", "kashmiri chilli, garam masala, kasuri methi", "Spices & Aromatics", False),
            ("Cashews", "10 whole", "Nuts & Seeds", True),
        ],
        [
            "Marinate chicken with curd, ginger-garlic paste, chilli powder, and salt for 30 minutes, then pan-sear until lightly charred.",
            "Simmer tomatoes, onion, cashews, and spices in 1 tbsp butter until soft, then blend smoothly.",
            "Strain puree into the pan, melt remaining butter, and simmer for 10 minutes.",
            "Add seared chicken pieces and cook 6 minutes until tender.",
            "Finish with cream and crushed kasuri methi.",
        ],
        [
            "Boneless chicken thighs remain much juicier than chicken breast in simmering sauces.",
        ],
    ),
    _r(
        "Hyderabadi Chicken Biryani",
        "Fragrant layered basmati rice and spiced marinated chicken steamed with saffron, mint, and fried onions.",
        "biryani.svg", "North Indian", "non-vegetarian", True, 30, 40, "Hard", 4, 580, True, ["dairy"],
        [
            ("Rice", "2 cups aged basmati rice", "Grains", False),
            ("Chicken", "500g bone-in pieces", "Protein", False),
            ("Curd", "3/4 cup yogurt", "Dairy", False),
            ("Onion", "3 large, thinly sliced", "Vegetables", False),
            ("Tomato", "1 medium, chopped", "Vegetables", False),
            ("Garlic", "6 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1.5 inch, grated", "Spices & Aromatics", False),
            ("Green Chilli", "3, slit", "Vegetables", False),
            ("Ghee", "3 tbsp", "Dairy", False),
            ("Spices", "biryani masala, cardamom, bay leaf, cloves", "Spices & Aromatics", False),
        ],
        [
            "Fry sliced onions until crisp golden brown (birista); reserve half for layering.",
            "Marinate chicken with curd, ginger, garlic, spices, green chillies, tomato, and half the fried onions for 30 minutes.",
            "Parboil soaked basmati rice with whole spices until 70 percent cooked and drain.",
            "Place marinated chicken in a heavy pot, layer parboiled rice on top, and drizzle ghee and fried onions.",
            "Seal tightly with a lid and cook on very low heat (dum) for 25 minutes.",
        ],
        [
            "Never overcook the parboiled rice before dum; 70% doneness guarantees long, separate grains.",
        ],
    ),
    _r(
        "Matar Paneer",
        "Home-style North Indian curry combining sweet green peas and paneer in a spiced onion-tomato gravy.",
        "paneer_curry.svg", "North Indian", "vegetarian", True, 15, 20, "Easy", 3, 390, True, ["dairy"],
        [
            ("Paneer", "200g cubed", "Dairy", False),
            ("Peas", "1 cup green peas", "Vegetables", False),
            ("Onion", "2 medium, chopped", "Vegetables", False),
            ("Tomato", "2 large, chopped", "Vegetables", False),
            ("Garlic", "4 cloves", "Spices & Aromatics", False),
            ("Ginger", "1 inch", "Spices & Aromatics", False),
            ("Green Chilli", "1", "Vegetables", False),
            ("Spices", "cumin, turmeric, coriander powder, garam masala", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Saute onions, ginger, garlic, and tomatoes with a pinch of salt until soft; blend into a smooth paste.",
            "Heat oil in a pan, crackle cumin, and cook the onion-tomato paste with spices for 6 minutes.",
            "Add green peas and 3/4 cup water; simmer covered for 6 minutes until peas are tender.",
            "Add paneer cubes and garam masala; simmer 4 minutes and garnish with coriander.",
        ],
        [
            "Blanch frozen peas briefly in hot water before adding so they stay bright green.",
        ],
    ),
    _r(
        "Stuffed Aloo Paratha",
        "Whole wheat flatbreads generously stuffed with zesty spiced mashed potatoes and served with curd.",
        "roti_paratha.svg", "North Indian", "vegetarian", False, 20, 20, "Medium", 3, 370, True, ["gluten", "dairy"],
        [
            ("Wheat", "2 cups whole wheat flour", "Grains", False),
            ("Potato", "3 large, boiled and mashed", "Vegetables", False),
            ("Onion", "1 small, finely minced", "Vegetables", False),
            ("Green Chilli", "2, finely chopped", "Vegetables", False),
            ("Ginger", "1 tsp grated", "Spices & Aromatics", False),
            ("Coriander Leaves", "3 tbsp finely chopped", "Spices & Aromatics", False),
            ("Spices", "1 tsp cumin, amchur, red chilli, salt", "Spices & Aromatics", False),
            ("Ghee", "3 tbsp for pan-roasting", "Dairy", False),
            ("Curd", "1 cup for serving", "Dairy", True),
        ],
        [
            "Knead wheat flour with water and a pinch of salt into a soft, pliable dough; rest 15 minutes.",
            "Mix mashed potatoes with minced onion, green chilli, ginger, coriander, and spices.",
            "Roll a dough ball into a small disc, place potato stuffing in the center, seal edges, and roll flat gently.",
            "Cook on a hot tawa, flipping and brushing with ghee until golden brown spots appear on both sides.",
            "Serve hot with chilled curd or butter.",
        ],
        [
            "Ensure boiled potatoes are completely cool and dry before stuffing so the dough doesn't tear.",
        ],
    ),
    _r(
        "Dhaba Style Egg Curry",
        "Protein-packed boiled eggs nestled in a bold spiced onion, tomato, and garlic gravy.",
        "egg_dish.svg", "North Indian", "egg", True, 15, 25, "Easy", 3, 350, False, ["egg"],
        [
            ("Egg", "4 large, hard-boiled", "Protein", False),
            ("Onion", "2 medium, finely chopped", "Vegetables", False),
            ("Tomato", "2 large, pureed", "Vegetables", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 inch, grated", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Spices", "cumin, turmeric, coriander, garam masala", "Spices & Aromatics", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Prick peeled boiled eggs with a fork and shallow fry in 1 tbsp oil with turmeric and chilli until lightly golden.",
            "In the remaining oil, crackle cumin and brown chopped onions thoroughly.",
            "Add ginger, garlic, green chillies, and saute 1 minute.",
            "Pour tomato puree and spices; cook until oil glistens on the sides.",
            "Add 1 cup warm water, simmer 5 minutes, add eggs, and cook 4 minutes more.",
        ],
        [
            "Pricking the eggs lets the spiced gravy infuse into the whites.",
        ],
    ),
    _r(
        "Kadai Paneer",
        "Vibrant stir-fried paneer and crunchy capsicum tossed with freshly crushed coriander and red chillies.",
        "paneer_curry.svg", "North Indian", "vegetarian", True, 15, 20, "Medium", 3, 410, False, ["dairy"],
        [
            ("Paneer", "250g cut into strips or cubes", "Dairy", False),
            ("Capsicum", "1 large green bell pepper, cubed", "Vegetables", False),
            ("Onion", "2 medium, one diced and one finely chopped", "Vegetables", False),
            ("Tomato", "3 medium, chopped", "Vegetables", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 inch, julienned", "Spices & Aromatics", False),
            ("Spices", "coriander seeds, cumin, chilli powder, garam masala", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Coarsely crush roasted coriander seeds and cumin for fresh kadai masala.",
            "Saute cubed onion petals and capsicum in 1 tsp oil on high heat for 2 minutes so they stay crunchy; set aside.",
            "Cook finely chopped onions, ginger, garlic, and tomatoes into a thick masala with the crushed spices.",
            "Toss in paneer cubes, sauteed capsicum, and onion petals; cook 3 minutes on medium heat.",
            "Garnish with ginger juliennes and fresh coriander.",
        ],
        [
            "High-heat searing keeps capsicum crisp rather than soggy.",
        ],
    ),
    _r(
        "Bhindi Masala",
        "Crisp stir-fried okra tossed with caramelized onions, tomatoes, tangy spices, and garlic.",
        "dal.svg", "North Indian", "vegan", True, 15, 20, "Easy", 3, 210, False, [],
        [
            ("Bhindi", "300g okra, washed, dried, and sliced", "Vegetables", False),
            ("Onion", "2 medium, thinly sliced", "Vegetables", False),
            ("Tomato", "1 medium, chopped", "Vegetables", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Green Chilli", "2, slit", "Vegetables", False),
            ("Spices", "turmeric, coriander powder, amchur, cumin", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Pat bhindi completely dry with a towel before slicing to eliminate sliminess.",
            "Stir-fry sliced bhindi in 1 tbsp oil for 6 minutes until crisp and lightly charred; remove.",
            "In remaining oil, crackle cumin and saute onions, garlic, and green chillies until golden.",
            "Add tomatoes and spices, cook 3 minutes, return bhindi, and toss for 3 minutes.",
        ],
        [
            "Adding salt only at the end prevents moisture release and stickiness.",
        ],
    ),
    _r(
        "Fragrant Jeera Rice",
        "Fluffy long-grain basmati rice tempered with crackling cumin seeds, ghee, and aromatic whole spices.",
        "rice_dish.svg", "North Indian", "vegetarian", True, 10, 15, "Easy", 3, 280, False, ["dairy"],
        [
            ("Rice", "1.5 cups basmati rice", "Grains", False),
            ("Ghee", "1.5 tbsp", "Dairy", False),
            ("Spices", "1.5 tsp cumin seeds, bay leaf, cardamom", "Spices & Aromatics", False),
            ("Green Chilli", "1, slit", "Vegetables", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
        ],
        [
            "Rinse basmati rice gently and soak for 20 minutes, then drain.",
            "Heat ghee in a heavy pot, add bay leaf, cardamom, cumin seeds, and slit green chilli.",
            "Once cumin crackles, gently stir in drained rice for 1 minute to coat in ghee.",
            "Add 2.75 cups hot water and salt, bring to a boil, cover, and simmer on low for 12 minutes.",
            "Fluff gently with a fork and garnish with coriander.",
        ],
        [
            "Let cooked rice rest covered for 5 minutes after turning off the stove.",
        ],
    ),

    # ==================== CHINESE (8) ====================
    _r(
        "Vegetable Hakka Noodles",
        "Smoky street-style wok-tossed noodles packed with crisp cabbage, carrots, capsicum, garlic, and soy.",
        "noodles.svg", "Chinese", "vegan", False, 15, 12, "Easy", 3, 380, True, ["gluten", "soy"],
        [
            ("Noodles", "200g hakka noodles", "Grains", False),
            ("Carrot", "1, julienned", "Vegetables", False),
            ("Capsicum", "1, thinly sliced", "Vegetables", False),
            ("Onion", "1, thinly sliced", "Vegetables", False),
            ("Beans", "6, thinly sliced diagonally", "Vegetables", False),
            ("Garlic", "5 cloves, finely minced", "Spices & Aromatics", False),
            ("Ginger", "1 tsp minced", "Spices & Aromatics", False),
            ("Green Chilli", "1, finely chopped", "Vegetables", False),
            ("Soy Sauce", "2 tbsp", "Condiments", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Boil noodles until al dente, drain, rinse with cold water, and toss with 1 tsp oil.",
            "Heat oil in a wok on high flame and stir-fry garlic, ginger, and green chilli for 20 seconds.",
            "Toss in onion, carrot, beans, and capsicum and stir-fry briskly for 2 minutes keeping them crunchy.",
            "Add boiled noodles, soy sauce, vinegar, black pepper, and salt.",
            "Toss vigorously on high heat for 2 minutes until smoky and evenly coated.",
        ],
        [
            "Always stir-fry on maximum flame so vegetables sear without steaming.",
        ],
    ),
    _r(
        "Classic Veg Fried Rice",
        "Wok-tossed aromatic fried rice studded with crisp carrots, beans, peas, garlic, and spring onions.",
        "fried_rice.svg", "Chinese", "vegan", True, 15, 10, "Easy", 2, 340, True, ["soy"],
        [
            ("Rice", "2 cups chilled cooked rice", "Grains", False),
            ("Carrot", "1/2 cup finely diced", "Vegetables", False),
            ("Beans", "1/3 cup finely chopped", "Vegetables", False),
            ("Peas", "1/3 cup", "Vegetables", False),
            ("Capsicum", "1/3 cup diced", "Vegetables", False),
            ("Onion", "1/2 cup chopped", "Vegetables", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Soy Sauce", "1.5 tbsp", "Condiments", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Heat oil in a wok until shimmering and saute garlic and chopped onions for 30 seconds.",
            "Add carrots, beans, peas, and capsicum; stir-fry on high heat for 3 minutes.",
            "Add cold cooked rice, breaking up any clumps gently.",
            "Drizzle soy sauce, add white/black pepper and salt, and toss briskly for 3 minutes.",
        ],
        [
            "Day-old refrigerated rice prevents mushy fried rice because the grains are dry and firm.",
        ],
    ),
    _r(
        "Indo-Chinese Chilli Paneer",
        "Crispy pan-seared paneer cubes tossed with onions, capsicum, garlic, and glossy chilli-soy sauce.",
        "paneer_curry.svg", "Chinese", "vegetarian", False, 15, 15, "Medium", 3, 420, True, ["dairy", "soy", "gluten"],
        [
            ("Paneer", "250g cubed", "Dairy", False),
            ("Capsicum", "1 large, cubed", "Vegetables", False),
            ("Onion", "1 large, cut into petals", "Vegetables", False),
            ("Garlic", "6 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 tsp minced", "Spices & Aromatics", False),
            ("Green Chilli", "3, slit", "Vegetables", False),
            ("Soy Sauce", "2 tbsp", "Condiments", False),
            ("All-Purpose Flour", "2 tbsp + 2 tbsp cornstarch", "Grains", False),
            ("Oil", "3 tbsp", "Pantry", False),
        ],
        [
            "Coat paneer cubes in a light batter of flour, cornstarch, pepper, and salt, and pan-fry until crisp golden.",
            "In a wok, stir-fry garlic, ginger, and slit green chillies for 20 seconds.",
            "Add onion petals and capsicum cubes; sear on high flame for 2 minutes.",
            "Add soy sauce, chilli sauce, and 1/4 cup water thickened with 1 tsp cornstarch.",
            "Toss in crispy paneer until coated in a glossy glaze.",
        ],
        [
            "Serve immediately while the paneer crust retains its crunch.",
        ],
    ),
    _r(
        "Egg Fried Rice",
        "Fast, satisfying wok-fried rice with fluffy scrambled eggs, garlic, peas, and toasted sesame notes.",
        "fried_rice.svg", "Chinese", "egg", True, 10, 10, "Easy", 2, 390, True, ["egg", "soy"],
        [
            ("Rice", "2 cups cooked cold rice", "Grains", False),
            ("Egg", "3 large, beaten", "Protein", False),
            ("Onion", "1/2 cup finely chopped", "Vegetables", False),
            ("Carrot", "1/3 cup diced", "Vegetables", False),
            ("Peas", "1/3 cup", "Vegetables", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Soy Sauce", "1.5 tbsp", "Condiments", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Heat 1 tbsp oil in a wok, pour beaten eggs, scramble into soft curds, and set aside.",
            "Heat remaining oil, stir-fry garlic, onion, carrots, and peas on high heat for 2 minutes.",
            "Add cold rice and soy sauce; toss vigorously for 2 minutes.",
            "Return scrambled eggs, season with pepper and salt, and toss together.",
        ],
        [
            "Slightly undercook the scrambled eggs at step 1 so they stay tender after the final toss.",
        ],
    ),
    _r(
        "Chicken Manchurian Gravy",
        "Juicy crispy chicken bites bathed in a savory garlic, ginger, and soy-chilli gravy.",
        "chicken_curry.svg", "Chinese", "non-vegetarian", False, 20, 20, "Medium", 3, 470, False, ["soy", "gluten", "egg"],
        [
            ("Chicken", "400g boneless, bite-sized", "Protein", False),
            ("Egg", "1 beaten", "Protein", False),
            ("All-Purpose Flour", "3 tbsp + cornstarch", "Grains", False),
            ("Garlic", "8 cloves, finely minced", "Spices & Aromatics", False),
            ("Ginger", "1.5 tsp minced", "Spices & Aromatics", False),
            ("Green Chilli", "2, chopped", "Vegetables", False),
            ("Onion", "1 medium, finely chopped", "Vegetables", False),
            ("Capsicum", "1/2 cup finely diced", "Vegetables", False),
            ("Soy Sauce", "2 tbsp", "Condiments", False),
            ("Oil", "3 tbsp", "Pantry", False),
        ],
        [
            "Toss chicken with egg, flour, cornstarch, pepper, and salt; pan-fry or deep-fry until crisp and cooked through.",
            "In a wok, saute garlic, ginger, green chilli, onion, and capsicum on high heat for 2 minutes.",
            "Pour 1 cup water with soy sauce and simmer.",
            "Stir in a slurry of 1 tbsp cornstarch in 2 tbsp water until glossy and thick.",
            "Fold in crispy chicken pieces and serve hot with fried rice or noodles.",
        ],
        [
            "Finely minced garlic is the hero flavor in Manchurian sauce—do not burn it.",
        ],
    ),
    _r(
        "Sweet Corn Vegetable Soup",
        "Warm, velvety Indo-Chinese soup brimming with sweet corn, crisp carrots, beans, and black pepper.",
        "soup.svg", "Chinese", "vegan", True, 10, 15, "Easy", 3, 180, False, ["soy"],
        [
            ("Sweet Corn", "1 cup kernels", "Vegetables", False),
            ("Carrot", "1/3 cup finely diced", "Vegetables", False),
            ("Beans", "1/4 cup finely diced", "Vegetables", False),
            ("Garlic", "3 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 tsp minced", "Spices & Aromatics", False),
            ("Onion", "1/4 cup finely chopped", "Vegetables", False),
            ("Soy Sauce", "1 tsp", "Condiments", False),
            ("Oil", "1 tbsp", "Pantry", False),
        ],
        [
            "Blend half of the sweet corn kernels with 1/4 cup water into a coarse puree.",
            "Heat oil in a saucepan and lightly saute garlic, ginger, and onion.",
            "Add carrots, beans, whole corn, corn puree, and 3.5 cups vegetable stock or water.",
            "Simmer for 8 minutes until vegetables are tender; thicken lightly with 1 tbsp cornstarch slurry.",
            "Season with soy sauce, white pepper, and vinegar.",
        ],
        [
            "Blending half the corn gives natural creaminess without adding dairy.",
        ],
    ),
    _r(
        "Schezwan Veg Noodles",
        "Fiery, tangy wok-fried noodles coated in spicy garlic chilli sauce and crisp vegetables.",
        "noodles.svg", "Chinese", "vegan", False, 15, 12, "Easy", 2, 395, False, ["gluten", "soy"],
        [
            ("Noodles", "200g boiled noodles", "Grains", False),
            ("Onion", "1 sliced", "Vegetables", False),
            ("Capsicum", "1 sliced", "Vegetables", False),
            ("Carrot", "1 julienned", "Vegetables", False),
            ("Garlic", "6 cloves, minced", "Spices & Aromatics", False),
            ("Ginger", "1 tsp minced", "Spices & Aromatics", False),
            ("Green Chilli", "2, chopped", "Vegetables", False),
            ("Soy Sauce", "1 tbsp", "Condiments", False),
            ("Spices", "2 tbsp schezwan sauce / chilli paste", "Condiments", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Heat oil in a screaming hot wok and flash-fry garlic, ginger, and green chillies.",
            "Toss in onion, carrot, and capsicum for 2 minutes on high flame.",
            "Add schezwan chilli paste and soy sauce, stirring quickly.",
            "Add boiled noodles and toss thoroughly for 2 minutes until vibrantly coated.",
        ],
        [
            "Adjust schezwan chilli paste to taste and finish with chopped spring onion greens.",
        ],
    ),
    _r(
        "Garlic Pepper Chicken Stir-Fry",
        "High-protein lean chicken breast seared with loads of garlic, capsicum, onions, and cracked pepper.",
        "chicken_curry.svg", "Chinese", "non-vegetarian", True, 15, 12, "Easy", 2, 330, False, ["soy"],
        [
            ("Chicken", "350g boneless breast, thinly sliced", "Protein", False),
            ("Capsicum", "1 sliced", "Vegetables", False),
            ("Onion", "1 sliced", "Vegetables", False),
            ("Garlic", "7 cloves, chopped", "Spices & Aromatics", False),
            ("Ginger", "1 tsp grated", "Spices & Aromatics", False),
            ("Soy Sauce", "1.5 tbsp", "Condiments", False),
            ("Spices", "1 tsp cracked black pepper", "Spices & Aromatics", False),
            ("Oil", "1.5 tbsp", "Pantry", False),
        ],
        [
            "Toss sliced chicken with soy sauce, black pepper, and a pinch of salt.",
            "Sear chicken in hot oil for 4 to 5 minutes until golden and cooked; remove.",
            "Saute garlic and ginger for 20 seconds, add onions and capsicum, and stir-fry 2 minutes.",
            "Return chicken, add a splash of water and pepper, and toss 1 minute.",
        ],
        [
            "Slicing chicken thinly across the grain keeps every bite tender.",
        ],
    ),

    # ==================== ITALIAN (7) ====================
    _r(
        "Spaghetti Aglio e Olio",
        "Minimalist Roman pasta tossed with golden toasted garlic, olive oil, chilli flakes, and herbs.",
        "pasta.svg", "Italian", "vegan", False, 5, 15, "Easy", 2, 410, True, ["gluten"],
        [
            ("Pasta", "200g spaghetti", "Grains", False),
            ("Garlic", "6 cloves, thinly sliced", "Spices & Aromatics", False),
            ("Green Chilli", "1 or 1 tsp chilli flakes", "Spices & Aromatics", False),
            ("Coriander Leaves", "1/4 cup fresh parsley or coriander", "Spices & Aromatics", False),
            ("Oil", "4 tbsp olive oil", "Pantry", False),
            ("Lemon", "1 tbsp zest & juice", "Produce", True),
        ],
        [
            "Boil spaghetti in generously salted water until al dente; reserve 1/2 cup starchy pasta water.",
            "Gently warm olive oil in a wide skillet and toast sliced garlic on low heat until pale golden.",
            "Add chilli flakes for 15 seconds, then pour in 1/3 cup pasta water to emulsify.",
            "Toss drained spaghetti into the garlic oil, stirring vigorously so starchy water forms a silky gloss.",
            "Finish with chopped herbs and optional lemon zest.",
        ],
        [
            "Never brown the garlic past pale gold, or it turns bitter.",
        ],
    ),
    _r(
        "Creamy Garlic Alfredo Pasta",
        "Comforting penne pasta coated in a luscious garlic, butter, milk, and melted cheese sauce.",
        "pasta.svg", "Italian", "vegetarian", False, 10, 15, "Easy", 2, 540, True, ["gluten", "dairy"],
        [
            ("Pasta", "200g penne or fettuccine", "Grains", False),
            ("Milk", "1.5 cups", "Dairy", False),
            ("Cheese", "1/2 cup grated mozzarella or cheddar", "Dairy", False),
            ("All-Purpose Flour", "1.5 tbsp", "Grains", False),
            ("Ghee", "2 tbsp butter", "Dairy", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Capsicum", "1/2 cup diced", "Vegetables", True),
            ("Spices", "1 tsp oregano, black pepper, chilli flakes", "Spices & Aromatics", False),
        ],
        [
            "Boil pasta until al dente and reserve 1/4 cup pasta water.",
            "Melt butter in a saucepan, saute minced garlic for 30 seconds, and whisk in flour for 1 minute.",
            "Slowly whisk in warm milk while stirring continuously until smooth and thickened.",
            "Stir in grated cheese, oregano, black pepper, and salt until melted.",
            "Fold in boiled pasta and sauteed veggies, loosening with pasta water if needed.",
        ],
        [
            "Adding warm milk gradually prevents any flour lumps in the white sauce.",
        ],
    ),
    _r(
        "Penne Arrabbiata",
        "Zesty Italian pasta simmered in a fiery crushed tomato, garlic, and olive oil sauce.",
        "pasta.svg", "Italian", "vegan", False, 10, 20, "Easy", 2, 370, True, ["gluten"],
        [
            ("Pasta", "200g penne", "Grains", False),
            ("Tomato", "4 ripe tomatoes, finely chopped or crushed", "Vegetables", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Onion", "1 small, finely diced", "Vegetables", False),
            ("Green Chilli", "1, minced or red chilli flakes", "Vegetables", False),
            ("Spices", "1 tsp Italian herbs & black pepper", "Spices & Aromatics", False),
            ("Oil", "2 tbsp olive oil", "Pantry", False),
        ],
        [
            "Cook penne in salted boiling water until al dente.",
            "Heat olive oil in a pan, saute onion, garlic, and chilli gently for 3 minutes.",
            "Add crushed tomatoes, salt, and herbs; simmer 12 minutes until rich and thick.",
            "Toss cooked penne into the sauce with a splash of pasta water for 1 minute.",
        ],
        [
            "A pinch of sugar balances sharp tomato acidity if your tomatoes aren't sweet.",
        ],
    ),
    _r(
        "Homemade Margherita Skillet Pizza",
        "Crisp golden crust topped with garlicky tomato sauce, bubbling cheese, and fresh herbs.",
        "pizza.svg", "Italian", "vegetarian", False, 20, 15, "Medium", 2, 510, True, ["gluten", "dairy"],
        [
            ("All-Purpose Flour", "1.5 cups", "Grains", False),
            ("Curd", "1/3 cup yogurt (or yeast)", "Dairy", False),
            ("Tomato", "3 medium, pureed", "Vegetables", False),
            ("Garlic", "3 cloves, minced", "Spices & Aromatics", False),
            ("Cheese", "1 cup grated mozzarella", "Dairy", False),
            ("Onion", "1/2 cup sliced", "Vegetables", True),
            ("Spices", "1 tsp oregano & chilli flakes", "Spices & Aromatics", False),
            ("Oil", "2 tbsp olive oil", "Pantry", False),
        ],
        [
            "Mix flour, curd, 1/2 tsp baking powder, salt, and water into a smooth dough; rest 15 minutes.",
            "Simmer tomato puree with minced garlic, olive oil, salt, and oregano for 8 minutes for quick pizza sauce.",
            "Roll dough into a thin disc, cook one side on a hot skillet for 2 minutes, and flip.",
            "Spread tomato sauce, scatter mozzarella cheese, cover with a lid, and cook on low for 6 minutes until cheese melts.",
        ],
        [
            "Covering the skillet traps steam-free dry heat that melts the cheese cleanly without an oven.",
        ],
    ),
    _r(
        "Creamy Vegetable Risotto",
        "Slow-stirred comforting rice cooked with garlic, onions, carrots, peas, and melted cheese.",
        "rice_dish.svg", "Italian", "vegetarian", True, 10, 25, "Medium", 2, 430, False, ["dairy"],
        [
            ("Rice", "1 cup short-grain or arborio rice", "Grains", False),
            ("Onion", "1 small, finely diced", "Vegetables", False),
            ("Garlic", "3 cloves, minced", "Spices & Aromatics", False),
            ("Carrot", "1/3 cup finely diced", "Vegetables", False),
            ("Peas", "1/3 cup", "Vegetables", False),
            ("Cheese", "1/3 cup grated cheese", "Dairy", False),
            ("Ghee", "2 tbsp butter", "Dairy", False),
            ("Spices", "1/2 tsp black pepper & oregano", "Spices & Aromatics", False),
        ],
        [
            "Saute diced onion, garlic, and carrot in 1 tbsp butter for 3 minutes.",
            "Add unwashed rice and toast for 2 minutes until edges turn translucent.",
            "Ladle in warm vegetable broth or water 1/2 cup at a time, stirring frequently until absorbed before adding more.",
            "Fold in peas during the last 5 minutes until rice is creamy and al dente.",
            "Remove from heat and stir in remaining butter, cheese, and black pepper.",
        ],
        [
            "Never rinse risotto rice—its surface starch is what makes the dish creamy.",
        ],
    ),
    _r(
        "Herb Roasted Garlic Potatoes",
        "Crispy-edged oven or skillet-roasted baby potatoes tossed with garlic, herbs, and olive oil.",
        "breakfast.svg", "Italian", "vegan", True, 10, 25, "Easy", 3, 240, False, [],
        [
            ("Potato", "4 medium, cubed", "Vegetables", False),
            ("Garlic", "5 cloves, minced", "Spices & Aromatics", False),
            ("Spices", "1 tsp Italian herbs, chilli flakes, pepper", "Spices & Aromatics", False),
            ("Coriander Leaves", "2 tbsp chopped herbs", "Spices & Aromatics", False),
            ("Oil", "2.5 tbsp olive oil", "Pantry", False),
        ],
        [
            "Parboil potato cubes in salted water for 5 minutes and drain well so edges rough up.",
            "Toss with olive oil, Italian herbs, pepper, and salt.",
            "Roast in a hot skillet or 210°C oven for 20 minutes until golden and crisp.",
            "Toss with minced garlic and fresh herbs in the final 2 minutes so garlic stays fragrant.",
        ],
        [
            "Drying parboiled potatoes thoroughly ensures crispy roasted edges.",
        ],
    ),
    _r(
        "Mediterranean Tomato Basil Soup",
        "Velvety roasted-tomato soup enriched with garlic, onions, herbs, and a touch of milk.",
        "soup.svg", "Italian", "vegetarian", True, 10, 20, "Easy", 2, 210, False, ["dairy"],
        [
            ("Tomato", "5 ripe tomatoes, quartered", "Vegetables", False),
            ("Onion", "1 medium, chopped", "Vegetables", False),
            ("Carrot", "1/2 small, chopped", "Vegetables", False),
            ("Garlic", "4 cloves", "Spices & Aromatics", False),
            ("Milk", "1/4 cup milk or cream", "Dairy", False),
            ("Ghee", "1 tbsp butter or olive oil", "Dairy", False),
            ("Spices", "1 tsp Italian herbs & black pepper", "Spices & Aromatics", False),
        ],
        [
            "Saute onion, garlic, carrot, and tomatoes in butter for 8 minutes until soft.",
            "Add 1.5 cups water and herbs; simmer 10 minutes.",
            "Blend completely smooth and return to low heat.",
            "Swirl in milk or cream, season with black pepper and salt, and serve hot.",
        ],
        [
            "A bit of carrot naturally sweetens tomato soup without refined sugar.",
        ],
    ),

    # ==================== CONTINENTAL (6) ====================
    _r(
        "Fluffy Vegetable Masala Omelette",
        "Protein-rich golden omelette folded around onions, tomatoes, green chillies, and melted cheese.",
        "egg_dish.svg", "Continental", "egg", True, 5, 8, "Easy", 1, 270, True, ["egg", "dairy"],
        [
            ("Egg", "3 large", "Protein", False),
            ("Onion", "2 tbsp finely chopped", "Vegetables", False),
            ("Tomato", "2 tbsp finely chopped", "Vegetables", False),
            ("Green Chilli", "1, finely chopped", "Vegetables", False),
            ("Coriander Leaves", "1 tbsp chopped", "Spices & Aromatics", False),
            ("Milk", "1 tbsp", "Dairy", False),
            ("Cheese", "2 tbsp grated", "Dairy", True),
            ("Ghee", "1 tsp butter or oil", "Dairy", False),
        ],
        [
            "Whisk eggs with milk, salt, and black pepper until frothy.",
            "Stir in chopped onion, tomato, green chilli, and coriander.",
            "Melt butter in a non-stick skillet over medium-low heat and pour in the egg mixture.",
            "When edges set and top is slightly creamy, sprinkle cheese, fold in half, and slide onto a plate.",
        ],
        [
            "Adding 1 tbsp milk makes the omelette noticeably fluffier.",
        ],
    ),
    _r(
        "Herb Grilled Garlic Chicken",
        "Juicy pan-grilled chicken fillets marinated in garlic, lemon, herbs, and black pepper.",
        "chicken_curry.svg", "Continental", "non-vegetarian", True, 15, 15, "Easy", 2, 320, True, [],
        [
            ("Chicken", "350g boneless chicken breasts", "Protein", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Lemon", "2 tbsp juice", "Produce", False),
            ("Spices", "1 tsp oregano, 1 tsp black pepper, paprika", "Spices & Aromatics", False),
            ("Oil", "2 tbsp olive oil", "Pantry", False),
            ("Beans", "1 cup steamed green beans for side", "Vegetables", True),
        ],
        [
            "Whisk olive oil, lemon juice, minced garlic, oregano, pepper, and salt; coat chicken and marinate 15 minutes.",
            "Heat a grill pan on medium-high and sear chicken for 5 to 6 minutes per side until golden and cooked through.",
            "Rest chicken on a board for 3 minutes before slicing so juices stay inside.",
            "Serve alongside steamed garlic green beans.",
        ],
        [
            "Pounding thick chicken breasts to an even thickness ensures moist, even cooking.",
        ],
    ),
    _r(
        "Creamy Spinach & Corn Toast",
        "Cafe-style toasted bread piled high with creamy garlicky spinach, sweet corn, and melted cheese.",
        "breakfast.svg", "Continental", "vegetarian", False, 10, 10, "Easy", 2, 360, False, ["gluten", "dairy"],
        [
            ("Wheat", "4 slices whole wheat bread", "Grains", False),
            ("Spinach", "1.5 cups chopped", "Vegetables", False),
            ("Sweet Corn", "1/2 cup boiled kernels", "Vegetables", False),
            ("Milk", "1/2 cup", "Dairy", False),
            ("All-Purpose Flour", "1 tbsp", "Grains", False),
            ("Cheese", "1/3 cup grated", "Dairy", False),
            ("Garlic", "3 cloves, minced", "Spices & Aromatics", False),
            ("Ghee", "1.5 tbsp butter", "Dairy", False),
        ],
        [
            "Melt 1 tbsp butter, saute garlic and spinach until wilted, then stir in flour for 1 minute.",
            "Whisk in milk slowly until creamy, then fold in sweet corn, pepper, and salt.",
            "Spoon the warm creamy mixture onto toasted bread slices.",
            "Top with grated cheese and toast under a lid or broiler until bubbly.",
        ],
        [
            "Squeeze excess water from spinach if frozen so the sauce stays thick.",
        ],
    ),
    _r(
        "Garlic Butter Mashed Potatoes",
        "Ultra-smooth restaurant-style mashed potatoes whipped with warm milk, roasted garlic, and butter.",
        "breakfast.svg", "Continental", "vegetarian", True, 10, 20, "Easy", 3, 290, False, ["dairy"],
        [
            ("Potato", "4 large, peeled and quartered", "Vegetables", False),
            ("Milk", "1/2 cup warm milk", "Dairy", False),
            ("Ghee", "3 tbsp butter", "Dairy", False),
            ("Garlic", "3 cloves, crushed", "Spices & Aromatics", False),
            ("Spices", "1/2 tsp black pepper & herbs", "Spices & Aromatics", False),
        ],
        [
            "Simmer potatoes in salted water for 15 minutes until fork-tender, then drain thoroughly.",
            "Warm milk, butter, and crushed garlic together in a small pot.",
            "Mash hot potatoes smoothly, folding in the warm garlic butter and milk gradually.",
            "Season with freshly cracked black pepper and chives or coriander.",
        ],
        [
            "Warming the milk and butter first prevents gummy mashed potatoes.",
        ],
    ),
    _r(
        "Crunchy Rainbow Garden Salad",
        "Fresh crisp salad of carrots, tomatoes, cucumber, onions, and chickpeas in a lemon-herb dressing.",
        "salad.svg", "Continental", "vegan", True, 12, 0, "Easy", 2, 195, False, [],
        [
            ("Tomato", "2 medium, diced", "Vegetables", False),
            ("Carrot", "1 large, grated or ribboned", "Vegetables", False),
            ("Onion", "1/2 small red onion, thinly sliced", "Vegetables", False),
            ("Capsicum", "1/2 diced", "Vegetables", False),
            ("Chickpeas", "1/2 cup boiled", "Lentils", False),
            ("Lemon", "2 tbsp fresh juice", "Produce", False),
            ("Oil", "1.5 tbsp olive oil", "Pantry", False),
            ("Spices", "black pepper & oregano", "Spices & Aromatics", False),
        ],
        [
            "Whisk olive oil, lemon juice, oregano, salt, and black pepper in a jar until emulsified.",
            "Combine chopped tomato, carrot, onion, capsicum, and chickpeas in a large salad bowl.",
            "Drizzle dressing over just before serving and toss gently.",
        ],
        [
            "Soak sliced red onions in cold water for 5 minutes to mellow their sharp bite.",
        ],
    ),
    _r(
        "Scrambled Egg Avocado & Herb Bowl",
        "Quick 10-minute high-protein breakfast bowl with soft scrambled eggs, sauteed tomatoes, and spinach.",
        "egg_dish.svg", "Continental", "egg", True, 5, 8, "Easy", 1, 310, False, ["egg", "dairy"],
        [
            ("Egg", "3 large", "Protein", False),
            ("Spinach", "1 cup baby spinach", "Vegetables", False),
            ("Tomato", "1 medium, diced", "Vegetables", False),
            ("Milk", "2 tbsp", "Dairy", False),
            ("Garlic", "1 clove, minced", "Spices & Aromatics", False),
            ("Ghee", "1 tsp butter", "Dairy", False),
            ("Spices", "black pepper & herbs", "Spices & Aromatics", False),
        ],
        [
            "Saute garlic, spinach, and diced tomato in a skillet for 2 minutes until wilted; transfer to a bowl.",
            "Whisk eggs with milk, salt, and pepper.",
            "Cook over low heat in butter, stirring gently with a spatula to form soft creamy ribbons.",
            "Serve eggs over the warm spinach-tomato base.",
        ],
        [
            "Pull scrambled eggs off the stove slightly early; residual heat finishes cooking them.",
        ],
    ),

    # ==================== MEXICAN (6) ====================
    _r(
        "Cheesy Bean & Corn Quesadilla",
        "Crisp golden tortillas stuffed with spiced beans, sweet corn, onions, capsicum, and melted cheese.",
        "tacos.svg", "Mexican", "vegetarian", False, 10, 10, "Easy", 2, 430, True, ["gluten", "dairy"],
        [
            ("Wheat", "4 wheat tortillas or chapatis", "Grains", False),
            ("Rajma", "1 cup mashed cooked beans", "Lentils", False),
            ("Sweet Corn", "1/2 cup", "Vegetables", False),
            ("Onion", "1/2 cup finely chopped", "Vegetables", False),
            ("Capsicum", "1/2 cup diced", "Vegetables", False),
            ("Cheese", "1 cup grated", "Dairy", False),
            ("Green Chilli", "1, minced", "Vegetables", False),
            ("Spices", "1 tsp cumin & paprika", "Spices & Aromatics", False),
            ("Oil", "1 tbsp", "Pantry", False),
        ],
        [
            "Saute onion, capsicum, green chilli, and sweet corn in 1 tsp oil for 3 minutes; stir in beans and spices.",
            "Lay a tortilla on a warm skillet, sprinkle cheese on half, spoon bean filling over it, and top with more cheese.",
            "Fold the tortilla over and toast 2 minutes per side until crisp and cheese melts.",
            "Slice into wedges and serve with salsa or curd dip.",
        ],
        [
            "Leftover whole-wheat rotis work seamlessly as homemade tortillas!",
        ],
    ),
    _r(
        "Crispy Spiced Bean Tacos",
        "Vibrant tacos loaded with cumin-spiced kidney beans, fresh tomato salsa, onions, and crisp greens.",
        "tacos.svg", "Mexican", "vegan", False, 15, 12, "Easy", 3, 350, True, ["gluten"],
        [
            ("Wheat", "6 small taco shells or tortillas", "Grains", False),
            ("Rajma", "1.5 cups cooked kidney beans", "Lentils", False),
            ("Tomato", "2 medium, finely diced", "Vegetables", False),
            ("Onion", "1 medium, finely diced", "Vegetables", False),
            ("Garlic", "3 cloves, minced", "Spices & Aromatics", False),
            ("Green Chilli", "1, finely chopped", "Vegetables", False),
            ("Coriander Leaves", "3 tbsp chopped", "Spices & Aromatics", False),
            ("Lemon", "2 tbsp fresh lime/lemon juice", "Produce", False),
            ("Spices", "1 tsp cumin, chilli powder, oregano", "Spices & Aromatics", False),
        ],
        [
            "Toss half the diced tomato, onion, green chilli, coriander, salt, and lemon juice together to make fresh pico de gallo.",
            "Saute garlic and remaining onion in 1 tbsp oil, add kidney beans and spices, and simmer 6 minutes while mashing slightly.",
            "Warm taco shells or tortillas on a dry skillet.",
            "Fill each taco with spiced beans and crown with fresh salsa.",
        ],
        [
            "Warming tortillas directly over the flame for a few seconds brings out authentic charred flavor.",
        ],
    ),
    _r(
        "Mexican Chicken Fajita Rice Bowl",
        "Wholesome burrito bowl layering lime-garlic rice, seared fajita chicken, peppers, and spiced beans.",
        "tacos.svg", "Mexican", "non-vegetarian", True, 15, 20, "Easy", 3, 480, True, [],
        [
            ("Rice", "1.5 cups cooked rice", "Grains", False),
            ("Chicken", "350g boneless strips", "Protein", False),
            ("Capsicum", "1 large, sliced", "Vegetables", False),
            ("Onion", "1 large, sliced", "Vegetables", False),
            ("Rajma", "1/2 cup cooked beans", "Lentils", False),
            ("Tomato", "1 diced", "Vegetables", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Lemon", "2 tbsp juice", "Produce", False),
            ("Spices", "cumin, paprika, chilli powder, oregano", "Spices & Aromatics", False),
            ("Oil", "2 tbsp", "Pantry", False),
        ],
        [
            "Toss cooked warm rice with fresh lemon juice and chopped coriander.",
            "Marinate chicken strips with cumin, paprika, oregano, garlic, and salt.",
            "Sear chicken in hot oil for 5 minutes; add sliced onions and capsicum and stir-fry 3 minutes.",
            "Assemble bowls with lime rice, warmed beans, diced tomatoes, and sizzling fajita chicken.",
        ],
        [
            "Keep the peppers slightly crisp for satisfying texture contrast.",
        ],
    ),
    _r(
        "Zesty Tomato Salsa & Loaded Nacho Bowl",
        "Fresh restaurant-style tomato-garlic salsa layered over spiced beans, sweet corn, and melted cheese.",
        "tacos.svg", "Mexican", "vegetarian", True, 10, 10, "Easy", 2, 340, False, ["dairy"],
        [
            ("Tomato", "3 ripe tomatoes, finely diced", "Vegetables", False),
            ("Onion", "1 small, diced", "Vegetables", False),
            ("Sweet Corn", "1/2 cup", "Vegetables", False),
            ("Rajma", "1/2 cup cooked beans", "Lentils", False),
            ("Green Chilli", "1, minced", "Vegetables", False),
            ("Garlic", "2 cloves, minced", "Spices & Aromatics", False),
            ("Cheese", "1/2 cup grated", "Dairy", False),
            ("Lemon", "1 tbsp juice", "Produce", False),
            ("Coriander Leaves", "2 tbsp chopped", "Spices & Aromatics", False),
        ],
        [
            "Combine diced tomatoes, half the onion, green chilli, garlic, coriander, lemon juice, and salt for fresh salsa.",
            "Warm beans and sweet corn in a skillet with cumin and remaining onion.",
            "Top with grated cheese, cover 2 minutes until melted, and spoon fresh cold salsa over the top.",
        ],
        [
            "Serving cold salsa over warm cheesy beans creates irresistible hot-and-fresh contrast.",
        ],
    ),
    _r(
        "Spicy Egg & Bean Breakfast Burrito",
        "Hearty wrapped burrito filled with scrambled eggs, spiced beans, onions, tomatoes, and cheese.",
        "tacos.svg", "Mexican", "egg", False, 10, 10, "Easy", 2, 420, False, ["egg", "gluten", "dairy"],
        [
            ("Wheat", "2 large tortillas or rotis", "Grains", False),
            ("Egg", "3 large, beaten", "Protein", False),
            ("Rajma", "1/2 cup warmed spiced beans", "Lentils", False),
            ("Onion", "1/4 cup chopped", "Vegetables", False),
            ("Tomato", "1/4 cup diced", "Vegetables", False),
            ("Green Chilli", "1, chopped", "Vegetables", False),
            ("Cheese", "1/3 cup grated", "Dairy", False),
            ("Oil", "1 tbsp", "Pantry", False),
        ],
        [
            "Saute onion, tomato, and green chilli in oil for 2 minutes, pour in beaten eggs, and scramble softly.",
            "Warm tortillas on a skillet; spread warmed spiced beans down the center.",
            "Layer scrambled eggs and cheese, roll tightly tucking in the ends, and toast seam-side down for 1 minute.",
        ],
        [
            "Don't overfill the tortilla so it rolls neatly without splitting.",
        ],
    ),
    _r(
        "One-Pan Mexican Veg Enchilada Skillet",
        "Cozy spiced rice, kidney beans, sweet corn, and tomatoes simmered in smoky tomato sauce under cheese.",
        "rice_dish.svg", "Mexican", "vegetarian", True, 10, 20, "Easy", 3, 390, False, ["dairy"],
        [
            ("Rice", "1 cup raw rice", "Grains", False),
            ("Tomato", "3 large, pureed", "Vegetables", False),
            ("Rajma", "1 cup cooked beans", "Lentils", False),
            ("Sweet Corn", "1/2 cup", "Vegetables", False),
            ("Onion", "1 medium, chopped", "Vegetables", False),
            ("Capsicum", "1 diced", "Vegetables", False),
            ("Garlic", "4 cloves, minced", "Spices & Aromatics", False),
            ("Cheese", "1/2 cup grated", "Dairy", False),
            ("Spices", "1 tsp cumin, chilli powder, oregano", "Spices & Aromatics", False),
            ("Oil", "1.5 tbsp", "Pantry", False),
        ],
        [
            "Saute onion, garlic, and capsicum in oil for 3 minutes, then add spices.",
            "Stir in raw rice, tomato puree, beans, corn, and 2 cups water.",
            "Bring to a boil, cover, and simmer 15 minutes until rice is tender.",
            "Scatter grated cheese on top, cover for 2 minutes until melted, and garnish with coriander.",
        ],
        [
            "Everything cooks in one skillet for effortless cleanup.",
        ],
    ),
]


def seed_database(db_path: Optional[str] = None) -> dict[str, int]:
    """Initialize schema and idempotently seed all ingredients and 55+ recipes."""
    init_db(db_path)
    image_manifest = _load_image_manifest()
    inserted_recipes = 0
    updated_images = 0
    inserted_ingredients = 0

    with db_session(db_path) as conn:
        for recipe in SEED_RECIPES:
            manifest_entry = image_manifest.get(recipe["title"])
            effective_image_url = (
                manifest_entry["image_url"]
                if manifest_entry and manifest_entry.get("image_url")
                else recipe["image_url"]
            )

            existing = conn.execute(
                "SELECT id, image_url FROM recipes WHERE title = ?", (recipe["title"],)
            ).fetchone()
            if existing:
                if manifest_entry and existing["image_url"] != effective_image_url:
                    conn.execute(
                        "UPDATE recipes SET image_url = ? WHERE id = ?",
                        (effective_image_url, existing["id"]),
                    )
                    updated_images += 1
                continue

            cursor = conn.execute(
                """
                INSERT INTO recipes (
                    title, description, image_url, cuisine, dietary_category,
                    is_gluten_free, prep_time_minutes, cook_time_minutes,
                    total_time_minutes, difficulty, servings, instructions_json,
                    cooking_tips_json, allergens_json, calories, is_popular, is_ai_generated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    recipe["title"],
                    recipe["description"],
                    effective_image_url,
                    recipe["cuisine"],
                    recipe["dietary_category"],
                    1 if recipe["is_gluten_free"] else 0,
                    recipe["prep_time_minutes"],
                    recipe["cook_time_minutes"],
                    recipe["total_time_minutes"],
                    recipe["difficulty"],
                    recipe["servings"],
                    json.dumps(recipe["instructions"]),
                    json.dumps(recipe["cooking_tips"]),
                    json.dumps(recipe["allergens"]),
                    recipe["calories"],
                    1 if recipe["is_popular"] else 0,
                ),
            )
            recipe_id = cursor.lastrowid
            inserted_recipes += 1

            for ing_name, quantity, category, is_optional in recipe["ingredients"]:
                norm = normalize_ingredient(ing_name)
                if not norm:
                    continue
                ing_row = conn.execute(
                    "SELECT id FROM ingredients WHERE normalized_name = ?", (norm,)
                ).fetchone()
                if ing_row:
                    ing_id = ing_row["id"]
                else:
                    is_indian = 1 if norm in COMMON_INDIAN_INGREDIENTS else 0
                    ing_cursor = conn.execute(
                        """
                        INSERT INTO ingredients (name, normalized_name, category, is_common_indian)
                        VALUES (?, ?, ?, ?)
                        """,
                        (ing_name.strip(), norm, category, is_indian),
                    )
                    ing_id = ing_cursor.lastrowid
                    inserted_ingredients += 1

                conn.execute(
                    """
                    INSERT OR IGNORE INTO recipe_ingredients (recipe_id, ingredient_id, quantity, is_optional)
                    VALUES (?, ?, ?, ?)
                    """,
                    (recipe_id, ing_id, quantity, 1 if is_optional else 0),
                )

        # Ensure all required common Indian staples exist in ingredients table
        indian_staples = [
            ("Rice", "Grains"),
            ("Wheat", "Grains"),
            ("Onion", "Vegetables"),
            ("Tomato", "Vegetables"),
            ("Potato", "Vegetables"),
            ("Carrot", "Vegetables"),
            ("Beans", "Vegetables"),
            ("Peas", "Vegetables"),
            ("Egg", "Protein"),
            ("Paneer", "Dairy"),
            ("Milk", "Dairy"),
            ("Curd", "Dairy"),
            ("Chicken", "Protein"),
            ("Fish", "Protein"),
            ("Coconut", "Produce"),
            ("Green Chilli", "Vegetables"),
            ("Garlic", "Spices & Aromatics"),
            ("Ginger", "Spices & Aromatics"),
            ("Spices", "Spices & Aromatics"),
        ]
        for staple_name, cat in indian_staples:
            norm = normalize_ingredient(staple_name)
            existing_ing = conn.execute(
                "SELECT id FROM ingredients WHERE normalized_name = ?", (norm,)
            ).fetchone()
            if not existing_ing:
                conn.execute(
                    "INSERT INTO ingredients (name, normalized_name, category, is_common_indian) VALUES (?, ?, ?, 1)",
                    (staple_name, norm, cat),
                )
                inserted_ingredients += 1
            else:
                conn.execute(
                    "UPDATE ingredients SET is_common_indian = 1 WHERE id = ?",
                    (existing_ing["id"],),
                )

        total_recipes = conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
        total_ingredients = conn.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0]

    return {
        "inserted_recipes": inserted_recipes,
        "updated_images": updated_images,
        "inserted_ingredients": inserted_ingredients,
        "total_recipes": total_recipes,
        "total_ingredients": total_ingredients,
    }


if __name__ == "__main__":
    stats = seed_database()
    print(f"Database seeded successfully: {stats}")
