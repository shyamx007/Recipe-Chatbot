# RecipeBot AI – Smart Recipe Suggestion Mobile Application

**Tagline:** *Your Personal Smart Cooking Assistant*

RecipeBot AI is a full-stack, mobile-first AI-powered recipe recommendation and cooking assistant application built with **React + Vite + Capacitor (Android)**, **Python + Flask**, **SQLite**, and the **Google Gemini API** (`google-genai` SDK).

It combines a **hybrid recommendation architecture**:
1. **Local SQLite Recommendation Engine (Works Offline Once Synced):** Matches available pantry ingredients with normalized synonym resolution, ranks recipes by ingredient match percentage, identifies missing ingredients, and strictly enforces dietary and allergy exclusions across 55 seeded recipes (including South Indian, North Indian, Chinese, Italian, Continental, and Mexican cuisines).
2. **Google Gemini AI Chef & Chatbot (Secure Backend-Only Integration):** Generates structured, schema-validated custom recipes (Indian, quick, healthy, alternative, or substitution-focused) and provides multi-turn conversational cooking assistance.

---

## Features

- **Home Screen:** Personalized welcome, recipe & ingredient search, quick Indian staple chips, cuisine & prep-time filters, recently viewed recipes, popular recipes, and suggested dishes.
- **Smart Ingredient Selection:** Predefined common Indian ingredients (`Rice`, `Wheat`, `Onion`, `Tomato`, `Potato`, `Carrot`, `Beans`, `Peas`, `Egg`, `Paneer`, `Milk`, `Curd`, `Chicken`, `Fish`, `Coconut`, `Green Chilli`, `Garlic`, `Ginger`, `Spices`), custom ingredient entry, multi-select, search, and browser Web Speech API voice input.
- **Recipe Recommendation Engine:** Ranks matching recipes by match percentage, displays available vs. missing ingredients, cooking time, difficulty, cuisine, and dietary tags while strictly excluding recipes that violate dietary restrictions or allergies.
- **AI Recipe Generator (Gemini):** Generates recipes for standard, Indian, quick, healthy, alternative, or substitution modes across customizable serving sizes. Strictly validates JSON output via Pydantic before displaying.
- **AI Cooking Chatbot (Gemini):** Context-aware multi-turn cooking Q&A with starter prompts (*"What can I cook with potatoes and onions?"*, *"How do I prepare dosa?"*, *"What can replace paneer?"*, etc.).
- **Recipe Details & Built-in Timer:** Food imagery, prep/cook times, servings, difficulty, interactive step-by-step checklist, cooking tips, star ratings, and a built-in countdown cooking timer.
- **Smart Ingredient Shopping Assistant:** Compares a recipe's ingredients against your kitchen inventory, classifies missing items as **Essential** or **Optional** with category icons and selection checkboxes, lets you choose **YES, ADD TO SHOPPING LIST** (persisting items to SQLite with a **Continue Cooking** flow) or **SKIP AND CONTINUE** (generating **Your Adjusted Recipe** with safe substitutions, omitted optional steps, and explicit warnings if a core essential ingredient lacks a substitute).
- **Voice-Assisted Step-by-Step Cooking ("Let's Start Cooking!"):** Offline device SpeechSynthesis narration with Play, Pause, Resume, Repeat Step, Next Step, Previous Step, Stop Voice, Auto-play toggle, voice speed/volume/voice selection, per-step timer detection, SQLite cooking progress tracking, and a completion celebration screen with Mark as Completed, Save to Favorites, Rating, and Return to Home.
- **Favorites & Shopping List:** Persistent favorites and smart shopping list with purchase toggling and item removal backed by SQLite.
- **Dietary & Cuisine Preferences + Dark Mode:** Supports Vegetarian, Vegan, Egg, Non-vegetarian, and Gluten-free diets, allergy exclusions, preferred cuisines, dark/light theme, and configurable backend endpoint URL for mobile deployments.

---

## Technology Stack

- **Frontend:** React 19, Vite 6, Modern CSS (fresh green & white theme + dark mode + safe-area handling), Lucide React icons
- **Mobile:** Capacitor 7 (`com.recipebot.app`), `@capacitor/app` (Android back navigation), `@capacitor/status-bar`
- **Backend:** Python 3.12, Flask 3.1, Flask-CORS, Pydantic
- **Database:** SQLite (`recipebot.db`) with relational tables and foreign key constraints
- **AI:** Google Gemini API via official `google-genai` Python SDK

---

## Architecture

```
RecipeBot/
├── backend/
│   ├── app.py                  # Flask entrypoint, CORS, error handlers, DB bootstrap
│   ├── config.py               # Environment configuration loader
│   ├── database.py             # SQLite schema, WAL mode, FK enforcement, serializer
│   ├── seed_data.py            # 55 realistic recipes & normalized Indian/global ingredients
│   ├── recipe_engine.py        # Ingredient matching, ranking, dietary & allergy filtering
│   ├── ai_engine.py            # Official google-genai SDK integration & JSON validation
│   ├── models/
│   │   └── schemas.py          # Pydantic request & strict AI response schemas
│   ├── routes/
│   │   └── api.py              # REST API endpoints + sliding-window AI rate limiter
│   ├── services/
│   │   └── normalizer.py       # Ingredient normalization & synonym mapping
│   ├── tests/
│   │   └── test_api.py         # Pytest suite (API, matching, diet/allergy, persistence, AI)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── public/images/dishes/   # Offline-ready food dish SVG illustrations
│   ├── src/
│   │   ├── components/         # RecipeCard, RecipeDetailModal, IngredientPicker, ToastContainer
│   │   ├── pages/              # HomePage, PantryPage, AIChefPage, SavedPage, ProfilePage
│   │   ├── services/           # api.js (configurable backend + cache), offlineEngine.js
│   │   ├── hooks/              # Toasts, Cooking Timer, Capacitor Navigation, Voice Input
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   ├── android/                # Capacitor Android native project (com.recipebot.app)
│   ├── capacitor.config.json
│   ├── vite.config.js
│   ├── .env.example
│   ├── .env.production.example
│   └── package.json
├── .gitignore
└── README.md
```

---

## Setup & Installation

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Create `backend/.env` from `.env.example`:

```bash
cp .env.example .env
```

### 2. Google Gemini API Configuration

1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Add it to `backend/.env` (never expose it in frontend JavaScript):

```env
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,capacitor://localhost,http://localhost,https://localhost
```

> **Note:** If `GEMINI_API_KEY` is not set, database-backed recipe browsing, ingredient matching, favorites, shopping list, ratings, and offline caching continue working normally. AI endpoints return HTTP `503` with a clear configuration message rather than fabricating fake AI results.

### 3. Database Setup

The Flask app automatically initializes and seeds `backend/recipebot.db` on startup. To initialize/seed manually:

```bash
cd backend
python seed_data.py
```

This creates and populates:
- `users`, `recipes`, `ingredients`, `recipe_ingredients`, `favorites`, `shopping_list`, `search_history`, `recipe_ratings`, and `recently_viewed` with 55 complete recipes.

### 4. Frontend Setup

```bash
cd frontend
npm install
```

---

## Running the Application Locally

Start the backend server (port `5000`):

```bash
cd backend
python app.py
```

In a second terminal, start the React/Vite development server (port `5173`):

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:5000`.

---

## Android APK Generation (Capacitor + Android Studio)

### 1. Configure Production HTTPS Backend URL

Never hardcode `localhost` in your production Android build. Host the Flask backend on an HTTPS server (e.g., Cloud Run, Render, Railway, or Fly.io) using `gunicorn`:

```bash
gunicorn -w 2 -b 0.0.0.0:$PORT app:app
```

Create `frontend/.env.production`:

```env
VITE_API_BASE_URL=https://api.your-recipebot-domain.com/api
```

You can also change the backend endpoint inside the app under **Profile -> Backend API Endpoint URL**.

### 2. Build & Sync Capacitor Android Project

```bash
cd frontend
npm run build
npx cap sync android
```

### 3. Generate APK in Android Studio

1. Open the Android project:
   ```bash
   npx cap open android
   ```
2. Wait for Gradle sync to complete in **Android Studio**.
3. For a debug APK, select **Build -> Build Bundle(s) / APK(s) -> Build APK(s)**.
   - Output location: `frontend/android/app/build/outputs/apk/debug/app-debug.apk`
4. Or build via CLI from `frontend/android` (requires Android SDK & JDK 17+):
   ```bash
   # Windows:
   gradlew.bat assembleDebug
   # macOS/Linux:
   ./gradlew assembleDebug
   ```
5. For a Play Store release build, select **Build -> Generate Signed Bundle / APK...** in Android Studio.

---

## REST API Documentation

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health, DB recipe/ingredient counts, Gemini key status |
| `GET` | `/api/ingredients` | List ingredients (`?search=...&indian=1`) |
| `GET` | `/api/recipes` | Browse/filter recipes (`?search=&cuisine=&dietary=&max_time=&popular=1`) |
| `GET` | `/api/recipes/{id}` | Recipe details + records in `recently_viewed` |
| `POST` | `/api/recipes/{id}/compare` | Compare recipe ingredients vs. kitchen inventory (`available`, `missing`, `essential`, `optional`) |
| `POST` | `/api/recipes/{id}/adapt` | Adapt recipe when skipping missing items (substitutions, skipped optionals, feasibility check) |
| `GET` / `PUT` | `/api/cooking-progress/{id}` | Retrieve or save current step & completed steps in SQLite |
| `POST` | `/api/cooking-progress/{id}/complete` | Mark recipe cooking session as completed |
| `POST` | `/api/recipes/save-ai` | Save a validated AI-generated recipe into SQLite |
| `POST` | `/api/recipes/{id}/rating` | Submit/update 1–5 star rating and review |
| `GET` | `/api/recently-viewed` | List recently viewed recipes |
| `POST` | `/api/suggest` | Rank recipes by available ingredients, diet, allergies, cuisine, and time |
| `POST` | `/api/ai-recipe` | Generate schema-validated recipe via Google Gemini (`RATE_LIMIT` protected) |
| `POST` | `/api/chat` | Context-aware cooking assistant chat via Google Gemini |
| `GET` | `/api/favorites` | List saved favorite recipes |
| `POST` | `/api/favorites` | Save a recipe (`{"recipe_id": 1}`) |
| `DELETE` | `/api/favorites/{id}` | Remove a favorite by recipe ID or favorite ID |
| `GET` | `/api/shopping-list` | List shopping list items |
| `POST` | `/api/shopping-list` | Add single item or batch of missing ingredients |
| `PATCH` | `/api/shopping-list/{id}` | Toggle `is_purchased` or update quantity |
| `DELETE` | `/api/shopping-list/{id}` | Delete an item from shopping list |
| `GET` / `PUT` | `/api/profile` | Read or update dietary preference, allergies, preferred cuisines, dark mode |
| `GET` | `/api/search-history` | Retrieve recent ingredient/recipe searches |

---

## Testing Instructions

Run the automated backend pytest suite:

```bash
cd backend
python -m pytest -v
```

Verify the frontend production bundle:

```bash
cd frontend
npm run build
```
