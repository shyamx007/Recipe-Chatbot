import React, {
  Suspense,
  lazy,
  memo,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  Home,
  Compass,
  MessageSquare,
  Heart,
  ShoppingCart,
  Timer,
  Loader2,
  Moon,
  Sun,
  SlidersHorizontal,
  AlertTriangle,
} from "lucide-react";
import { api, getBackendConfigError } from "./services/api";
import { matchRecipesLocally } from "./services/offlineEngine";
import {
  cookingTimerStore,
  useCapacitorNavigation,
  useCookingTimer,
  useToasts,
} from "./hooks/useAppHooks";
import { ToastContainer } from "./components/ToastContainer";
import { HomePage } from "./pages/HomePage";

const DiscoverPage = lazy(() => import("./pages/DiscoverPage"));
const ChatPage = lazy(() => import("./pages/ChatPage"));
const FavoritesPage = lazy(() => import("./pages/FavoritesPage"));
const ShoppingListPage = lazy(() => import("./pages/ShoppingListPage"));
const RecipeDetailModal = lazy(() => import("./components/RecipeDetailModal"));
const PreferencesModal = lazy(() => import("./components/PreferencesModal"));
const GuidedCookingModal = lazy(() => import("./components/GuidedCookingModal"));

const NAV_ITEMS = [
  { id: "home", label: "Home", shortLabel: "Home", icon: Home },
  { id: "discover", label: "Discover Recipes", shortLabel: "Discover", icon: Compass },
  { id: "chat", label: "Cooking Chatbot", shortLabel: "Chatbot", icon: MessageSquare },
  { id: "favorites", label: "Favorites", shortLabel: "Favorites", icon: Heart },
  { id: "shopping", label: "Shopping List", shortLabel: "Shopping", icon: ShoppingCart },
];

const TopBarTimer = memo(function TopBarTimer() {
  const timer = useCookingTimer();
  if (timer.secondsLeft <= 0) return null;
  return (
    <button
      type="button"
      className="timer-chip-top"
      onClick={cookingTimerStore.togglePause}
      title={timer.label}
      aria-label={`Cooking timer ${timer.formatted}`}
    >
      <Timer size={14} /> <span>{timer.formatted}</span>
    </button>
  );
});

function PageFallback() {
  return (
    <div className="loading-card" role="status">
      <Loader2 size={24} className="spin text-green" />
      <span>Loading view...</span>
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState("home");
  const [loadingInit, setLoadingInit] = useState(true);
  const [health, setHealth] = useState(null);
  const [offlineMode, setOfflineMode] = useState(false);
  const [backendConfigError, setBackendConfigError] = useState(() => getBackendConfigError());
  const [prefsOpen, setPrefsOpen] = useState(false);

  const [profile, setProfile] = useState({
    name: "Home Chef",
    dietary_preference: "all",
    allergies: [],
    preferred_cuisines: ["South Indian", "North Indian"],
    dark_mode: false,
  });

  const [allRecipes, setAllRecipes] = useState([]);
  const [recentRecipes, setRecentRecipes] = useState([]);
  const [allIngredients, setAllIngredients] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [shoppingItems, setShoppingItems] = useState([]);

  // Ingredient matching state
  const [selectedIngredients, setSelectedIngredients] = useState([]);
  const [dietaryFilter, setDietaryFilter] = useState("all");
  const [cuisineFilter, setCuisineFilter] = useState("all");
  const [maxTimeFilter, setMaxTimeFilter] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [matchLoading, setMatchLoading] = useState(false);

  // Active recipe detail modal & guided cooking mode
  const [selectedRecipe, setSelectedRecipe] = useState(null);
  const [cookingRecipe, setCookingRecipe] = useState(null);

  const lastSuggestKeyRef = useRef("");
  const suggestAbortRef = useRef(null);

  const { toasts, showToast, dismissToast } = useToasts();

  const handleBack = useCallback(() => {
    if (cookingRecipe) {
      if (window.confirm("Leave Guided Cooking Mode? Your current step progress will close.")) {
        setCookingRecipe(null);
      }
      return true;
    }
    if (prefsOpen) {
      setPrefsOpen(false);
      return true;
    }
    if (selectedRecipe) {
      setSelectedRecipe(null);
      return true;
    }
    if (activeTab !== "home") {
      setActiveTab("home");
      return true;
    }
    return false;
  }, [cookingRecipe, prefsOpen, selectedRecipe, activeTab]);

  useCapacitorNavigation({
    darkMode: Boolean(profile?.dark_mode),
    onBack: handleBack,
  });

  useEffect(() => {
    document.documentElement.setAttribute(
      "data-theme",
      profile?.dark_mode ? "dark" : "light"
    );
  }, [profile?.dark_mode]);

  useEffect(() => {
    return () => {
      suggestAbortRef.current?.abort();
    };
  }, []);

  const loadInitialData = useCallback(async () => {
    setLoadingInit(true);
    const cfgError = getBackendConfigError();
    setBackendConfigError(cfgError);
    try {
      const [healthRes, profRes, ingRes, recRes, recentRes, favRes, shopRes] =
        await Promise.all([
          api.getHealth().catch(() => null),
          api.getProfile(),
          api.getIngredients(),
          api.getRecipes({ limit: 80 }),
          api.getRecentlyViewed(),
          api.getFavorites(),
          api.getShoppingList(),
        ]);

      setHealth(healthRes);
      setOfflineMode(Boolean(recRes?.offline));

      const resolvedDiet = profRes?.profile?.dietary_preference || "all";
      const resolvedAllergies = profRes?.profile?.allergies || [];
      if (profRes?.profile) {
        setProfile(profRes.profile);
        setDietaryFilter(resolvedDiet);
      }

      setAllIngredients(ingRes?.ingredients || []);
      const fetchedRecipes = recRes?.recipes || [];
      setAllRecipes(fetchedRecipes);
      const initialSuggestions =
        resolvedDiet !== "all" || resolvedAllergies.length > 0
          ? matchRecipesLocally(fetchedRecipes, {
              ingredients: [],
              dietary_preference: resolvedDiet,
              allergies: resolvedAllergies,
              cuisine: "all",
            })
          : fetchedRecipes;
      setSuggestions(initialSuggestions);
      setRecentRecipes(recentRes?.recipes || []);
      setFavorites(favRes?.favorites || []);
      setShoppingItems(shopRes?.items || []);

      lastSuggestKeyRef.current = JSON.stringify({
        ings: [],
        diet: resolvedDiet,
        cuis: "all",
        maxT: "",
        allergies: resolvedAllergies,
      });
    } catch (err) {
      showToast(err.message || "Failed to load initial app data", "error");
    } finally {
      setLoadingInit(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const runSuggestions = useCallback(
    async (
      overrideIngredients = null,
      overrideDiet = null,
      overrideCuisine = null,
      overrideMaxTime = null,
      force = false,
      overrideAllergies = null
    ) => {
      const ings = overrideIngredients ?? selectedIngredients;
      const diet = overrideDiet ?? dietaryFilter;
      const cuis = overrideCuisine ?? cuisineFilter;
      const maxT = overrideMaxTime ?? maxTimeFilter;
      const allergies = overrideAllergies ?? profile?.allergies ?? [];

      const queryKey = JSON.stringify({ ings, diet, cuis, maxT, allergies });
      if (!force && queryKey === lastSuggestKeyRef.current) {
        return;
      }

      suggestAbortRef.current?.abort();
      const controller = new AbortController();
      suggestAbortRef.current = controller;

      setMatchLoading(true);
      try {
        const res = await api.suggestRecipes(
          {
            ingredients: ings,
            dietary_preference: diet,
            allergies,
            cuisine: cuis,
            max_prep_time: maxT ? Number(maxT) : null,
            limit: 40,
          },
          controller.signal
        );
        lastSuggestKeyRef.current = queryKey;
        setSuggestions(res.recipes || []);
        setOfflineMode(Boolean(res.offline));
      } catch (err) {
        if (err?.name !== "AbortError") {
          showToast(err.message || "Recommendation query failed", "error");
        }
      } finally {
        if (suggestAbortRef.current === controller) {
          setMatchLoading(false);
        }
      }
    },
    [selectedIngredients, dietaryFilter, cuisineFilter, maxTimeFilter, profile?.allergies, showToast]
  );

  const handleAddIngredient = useCallback((name) => {
    const clean = name.trim();
    if (!clean) return;
    setSelectedIngredients((prev) =>
      prev.some((i) => i.toLowerCase() === clean.toLowerCase()) ? prev : [...prev, clean]
    );
  }, []);

  const handleRemoveIngredient = useCallback((name) => {
    const lower = name.toLowerCase();
    setSelectedIngredients((prev) => prev.filter((i) => i.toLowerCase() !== lower));
  }, []);

  const handleClearIngredients = useCallback(() => {
    setSelectedIngredients([]);
  }, []);

  const handleOpenRecipe = useCallback(async (recipe) => {
    setSelectedRecipe(recipe);
    if (!recipe?.id) return;
    try {
      const res = await api.getRecipeDetail(recipe.id, true);
      if (res?.recipe) {
        setSelectedRecipe((prev) =>
          prev && prev.id === res.recipe.id
            ? {
                ...res.recipe,
                match_percentage: prev.match_percentage ?? res.recipe.match_percentage,
                available_ingredients:
                  prev.available_ingredients ?? res.recipe.available_ingredients,
                missing_ingredients:
                  prev.missing_ingredients ?? res.recipe.missing_ingredients,
              }
            : prev
        );
        const recents = await api.getRecentlyViewed().catch(() => null);
        if (recents?.recipes) setRecentRecipes(recents.recipes);
      }
    } catch {
      // Keep cached recipe open if offline
    }
  }, []);

  const handleCloseModal = useCallback(() => {
    setSelectedRecipe(null);
  }, []);

  const handleToggleFavorite = useCallback(
    async (recipe) => {
      if (!recipe?.id) return;
      const currentlyFav = Boolean(recipe.is_favorite);
      try {
        if (currentlyFav) {
          await api.removeFavorite(recipe.id);
          showToast(`Removed "${recipe.title}" from favorites`, "info");
        } else {
          await api.addFavorite(recipe.id);
          showToast(`Saved "${recipe.title}" to favorites`, "success");
        }

        const patchFlag = (list) =>
          list.map((r) => (r.id === recipe.id ? { ...r, is_favorite: !currentlyFav } : r));

        setAllRecipes(patchFlag);
        setSuggestions(patchFlag);
        setRecentRecipes(patchFlag);
        setSelectedRecipe((prev) =>
          prev && prev.id === recipe.id ? { ...prev, is_favorite: !currentlyFav } : prev
        );
        setCookingRecipe((prev) =>
          prev && prev.id === recipe.id ? { ...prev, is_favorite: !currentlyFav } : prev
        );

        const favRes = await api.getFavorites();
        setFavorites(favRes.favorites || []);
      } catch (err) {
        showToast(err.message || "Could not update favorites", "error");
      }
    },
    [showToast]
  );

  const handleAddMissingAndGoToShopping = useCallback(
    async (missingItems, recipe) => {
      if (!missingItems?.length) return;
      try {
        const recipeId = recipe?.id || null;
        const payloadItems = missingItems.map((m) =>
          typeof m === "string"
            ? { ingredient_name: m, quantity: "", recipe_id: recipeId }
            : {
                ingredient_name: m.name || m.ingredient_name,
                quantity: m.quantity || "",
                category: m.category || "Groceries",
                recipe_id: recipeId,
              }
        );
        const res = await api.addShoppingItems({ items: payloadItems });
        setShoppingItems(res.items || []);
        showToast(`Added ${payloadItems.length} item(s) to Shopping List`, "success");
        setSelectedRecipe(null);
        setActiveTab("shopping");
      } catch (err) {
        showToast(err.message || "Failed to update shopping list", "error");
      }
    },
    [showToast]
  );

  const handleAddSingleShoppingItem = useCallback(
    async (name, quantity) => {
      try {
        const res = await api.addShoppingItems({
          ingredient_name: name,
          quantity,
          category: "Groceries",
        });
        setShoppingItems(res.items || []);
        showToast(`Added ${name} to shopping list`, "success");
      } catch (err) {
        showToast(err.message || "Failed to add item", "error");
      }
    },
    [showToast]
  );

  const handleTogglePurchased = useCallback(
    async (item) => {
      try {
        const res = await api.updateShoppingItem(item.id, {
          is_purchased: !item.is_purchased,
        });
        setShoppingItems((prev) =>
          prev.map((s) => (s.id === item.id ? { ...s, is_purchased: res.item.is_purchased } : s))
        );
      } catch (err) {
        showToast(err.message || "Failed to update item", "error");
      }
    },
    [showToast]
  );

  const handleDeleteShoppingItem = useCallback(
    async (id) => {
      try {
        await api.deleteShoppingItem(id);
        setShoppingItems((prev) => prev.filter((s) => s.id !== id));
        showToast("Removed from shopping list", "info");
      } catch (err) {
        showToast(err.message || "Failed to delete item", "error");
      }
    },
    [showToast]
  );

  const handleRateRecipe = useCallback(
    async (recipeId, rating) => {
      try {
        const res = await api.rateRecipe(recipeId, rating);
        if (res?.recipe) {
          const patchRating = (r) =>
            r.id === recipeId
              ? {
                  ...r,
                  average_rating: res.recipe.average_rating,
                  rating_count: res.recipe.rating_count,
                  user_rating: res.recipe.user_rating,
                }
              : r;
          setSelectedRecipe((prev) => (prev ? patchRating(prev) : prev));
          setCookingRecipe((prev) => (prev ? patchRating(prev) : prev));
          setAllRecipes((prev) => prev.map(patchRating));
          showToast(`Rated ${rating} ★ — thank you!`, "success");
        }
      } catch (err) {
        showToast(err.message || "Could not submit rating", "error");
      }
    },
    [showToast]
  );

  const handleSaveProfile = useCallback(
    async (updates) => {
      try {
        const res = await api.updateProfile(updates);
        setProfile(res.profile);
        if (updates.dietary_preference) {
          setDietaryFilter(updates.dietary_preference);
        }
        if (updates.dietary_preference !== undefined || updates.allergies !== undefined) {
          runSuggestions(
            null,
            updates.dietary_preference ?? res.profile?.dietary_preference ?? dietaryFilter,
            null,
            null,
            true,
            res.profile?.allergies ?? []
          );
        }
        showToast("Preferences saved", "success");
      } catch (err) {
        showToast(err.message || "Failed to save profile", "error");
      }
    },
    [dietaryFilter, runSuggestions, showToast]
  );

  const handleChangeDietaryFilter = useCallback(
    (val) => {
      setDietaryFilter(val);
      runSuggestions(null, val, null, null);
    },
    [runSuggestions]
  );

  const handleChangeCuisineFilter = useCallback(
    (val) => {
      setCuisineFilter(val);
      runSuggestions(null, null, val, null);
    },
    [runSuggestions]
  );

  const handleChangeMaxTimeFilter = useCallback(
    (val) => {
      setMaxTimeFilter(val);
      runSuggestions(null, null, null, val);
    },
    [runSuggestions]
  );

  const handleResetFilters = useCallback(() => {
    setSelectedIngredients([]);
    setDietaryFilter("all");
    setCuisineFilter("all");
    setMaxTimeFilter("");
    runSuggestions([], "all", "all", "", true);
  }, [runSuggestions]);

  const handleForceRunMatch = useCallback(() => {
    runSuggestions(null, null, null, null, true);
  }, [runSuggestions]);

  const handleSelectNav = useCallback(
    (tabId) => {
      setActiveTab(tabId);
      if (tabId === "discover") {
        runSuggestions();
      }
    },
    [runSuggestions]
  );

  const handleGoToDiscover = useCallback(() => {
    setActiveTab("discover");
    runSuggestions();
  }, [runSuggestions]);

  const handleStartCooking = useCallback((recipeToCook) => {
    setSelectedRecipe(null);
    setCookingRecipe(recipeToCook);
  }, []);

  const handleCloseCooking = useCallback(() => {
    setCookingRecipe(null);
  }, []);

  const handleReturnHomeFromCooking = useCallback(() => {
    setCookingRecipe(null);
    setActiveTab("home");
  }, []);

  const pendingShopCount = useMemo(
    () => shoppingItems.filter((i) => !i.is_purchased).length,
    [shoppingItems]
  );

  const favCount = favorites.length;

  return (
    <div className="app-shell">
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />

      <header className="top-bar">
        <div
          className="brand-lockup"
          onClick={() => setActiveTab("home")}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === " ") setActiveTab("home");
          }}
        >
          <span className="brand-badge">RB</span>
          <div>
            <strong>RecipeBot AI</strong>
            <small>Smart Recipe Discovery</small>
          </div>
        </div>

        <div className="top-bar-actions">
          <TopBarTimer />
          <button
            type="button"
            className="icon-btn-top"
            onClick={() => handleSaveProfile({ dark_mode: !profile?.dark_mode })}
            aria-label="Toggle dark mode"
            title={profile?.dark_mode ? "Switch to Light mode" : "Switch to Dark mode"}
          >
            {profile?.dark_mode ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button
            type="button"
            className="icon-btn-top"
            onClick={() => setPrefsOpen(true)}
            aria-label="Kitchen preferences"
            title="Dietary preferences & settings"
          >
            <SlidersHorizontal size={18} />
          </button>
        </div>
      </header>

      <nav className="app-nav" aria-label="Main Navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          const badge =
            item.id === "shopping"
              ? pendingShopCount
              : item.id === "favorites"
                ? favCount
                : 0;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${active ? "active" : ""}`}
              onClick={() => handleSelectNav(item.id)}
              aria-label={item.label}
              aria-current={active ? "page" : undefined}
            >
              <span className="nav-icon-wrap">
                <Icon size={20} strokeWidth={active ? 2.3 : 1.9} />
                {badge > 0 && <span className="nav-badge">{badge > 99 ? "99+" : badge}</span>}
              </span>
              <span className="nav-label-short">{item.shortLabel}</span>
              <span className="nav-label-full">{item.label}</span>
            </button>
          );
        })}
      </nav>

      <main className="main-viewport">
        {backendConfigError && (
          <div className="warning-banner" role="alert">
            <AlertTriangle size={18} />
            <div style={{ flex: 1 }}>
              <strong>Backend URL Configuration Required</strong>
              <p>{backendConfigError}</p>
            </div>
            <button
              type="button"
              className="btn-secondary-sm"
              onClick={() => setPrefsOpen(true)}
            >
              Configure URL
            </button>
          </div>
        )}
        {loadingInit ? (
          <div className="splash-loader">
            <Loader2 size={32} className="spin text-green" />
            <p>Loading RecipeBot AI kitchen...</p>
          </div>
        ) : (
          <Suspense fallback={<PageFallback />}>
            {activeTab === "home" && (
              <HomePage
                profile={profile}
                allRecipes={allRecipes}
                recentRecipes={recentRecipes}
                allIngredients={allIngredients}
                selectedIngredients={selectedIngredients}
                onAddIngredient={handleAddIngredient}
                onRemoveIngredient={handleRemoveIngredient}
                onClearIngredients={handleClearIngredients}
                onOpenRecipe={handleOpenRecipe}
                onToggleFavorite={handleToggleFavorite}
                onGoToDiscover={handleGoToDiscover}
                onToast={showToast}
              />
            )}

            {activeTab === "discover" && (
              <DiscoverPage
                allIngredients={allIngredients}
                selectedIngredients={selectedIngredients}
                onAddIngredient={handleAddIngredient}
                onRemoveIngredient={handleRemoveIngredient}
                onClearIngredients={handleClearIngredients}
                dietaryFilter={dietaryFilter}
                onChangeDietaryFilter={handleChangeDietaryFilter}
                cuisineFilter={cuisineFilter}
                onChangeCuisineFilter={handleChangeCuisineFilter}
                maxTimeFilter={maxTimeFilter}
                onChangeMaxTimeFilter={handleChangeMaxTimeFilter}
                allergies={profile?.allergies || []}
                suggestions={suggestions}
                loading={matchLoading}
                offlineMode={offlineMode}
                onRunMatch={handleForceRunMatch}
                onResetFilters={handleResetFilters}
                onOpenRecipe={handleOpenRecipe}
                onToggleFavorite={handleToggleFavorite}
                onToast={showToast}
              />
            )}

            {activeTab === "chat" && (
              <ChatPage
                aiConfigured={Boolean(health?.ai_configured)}
                selectedIngredients={selectedIngredients}
                profile={profile}
                onToast={showToast}
              />
            )}

            {activeTab === "favorites" && (
              <FavoritesPage
                favorites={favorites}
                onOpenRecipe={handleOpenRecipe}
                onToggleFavorite={handleToggleFavorite}
              />
            )}

            {activeTab === "shopping" && (
              <ShoppingListPage
                shoppingItems={shoppingItems}
                onAddShoppingItem={handleAddSingleShoppingItem}
                onTogglePurchased={handleTogglePurchased}
                onDeleteShoppingItem={handleDeleteShoppingItem}
              />
            )}
          </Suspense>
        )}
      </main>

      <Suspense fallback={null}>
        {selectedRecipe && (
          <RecipeDetailModal
            recipe={selectedRecipe}
            selectedIngredients={selectedIngredients}
            onClose={handleCloseModal}
            onToggleFavorite={handleToggleFavorite}
            onAddMissingAndGoToShopping={handleAddMissingAndGoToShopping}
            onStartCooking={handleStartCooking}
            onRateRecipe={handleRateRecipe}
            onToast={showToast}
          />
        )}

        {cookingRecipe && (
          <GuidedCookingModal
            recipe={cookingRecipe}
            profile={profile}
            selectedIngredients={selectedIngredients}
            aiConfigured={Boolean(health?.ai_configured)}
            onToggleFavorite={handleToggleFavorite}
            onRateRecipe={handleRateRecipe}
            onReturnHome={handleReturnHomeFromCooking}
            onClose={handleCloseCooking}
            onToast={showToast}
          />
        )}

        {prefsOpen && (
          <PreferencesModal
            open={prefsOpen}
            profile={profile}
            health={health}
            onClose={() => setPrefsOpen(false)}
            onSaveProfile={handleSaveProfile}
            onReconnectBackend={loadInitialData}
            onToast={showToast}
          />
        )}
      </Suspense>
    </div>
  );
}
