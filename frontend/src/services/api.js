/**
 * API client for RecipeBot AI with configurable backend URL,
 * in-flight GET request deduplication, structured errors, and offline cache fallback.
 */

import { compareRecipeLocally, matchRecipesLocally } from "./offlineEngine";

const STORAGE_KEYS = {
  API_URL: "recipebot_api_base_url",
  RECIPES: "recipebot_cached_recipes",
  INGREDIENTS: "recipebot_cached_ingredients",
  RECENT: "recipebot_cached_recent",
  FAVORITES: "recipebot_cached_favorites",
  SHOPPING: "recipebot_cached_shopping",
  PROFILE: "recipebot_cached_profile",
  COOKING_PROGRESS: "recipebot_cooking_progress_v1",
};

const inFlightGets = new Map();

function normalizeBaseUrl(raw) {
  const trimmed = raw.trim().replace(/\/+$/, "");
  if (/^https?:\/\/[^/]+$/i.test(trimmed)) {
    return `${trimmed}/api`;
  }
  return trimmed;
}

export function getApiBaseUrl() {
  const saved = localStorage.getItem(STORAGE_KEYS.API_URL);
  if (saved && saved.trim()) {
    return normalizeBaseUrl(saved);
  }
  const envUrl = import.meta.env.VITE_API_BASE_URL;
  if (envUrl && envUrl.trim()) {
    return normalizeBaseUrl(envUrl);
  }
  return "/api";
}

export function setCustomApiBaseUrl(url) {
  if (!url || !url.trim()) {
    localStorage.removeItem(STORAGE_KEYS.API_URL);
  } else {
    localStorage.setItem(STORAGE_KEYS.API_URL, normalizeBaseUrl(url));
  }
}

function readCache(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function writeCache(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore quota errors
  }
}

async function request(path, options = {}) {
  const baseUrl = getApiBaseUrl();
  const url = `${baseUrl}${path}`;
  const method = (options.method || "GET").toUpperCase();

  // Deduplicate simultaneous identical GET requests without custom signal
  if (method === "GET" && !options.signal && inFlightGets.has(url)) {
    return inFlightGets.get(url);
  }

  const exec = (async () => {
    const headers = {
      "Content-Type": "application/json; charset=utf-8",
      Accept: "application/json; charset=utf-8",
      ...(options.headers || {}),
    };

    let res;
    try {
      res = await fetch(url, { ...options, headers });
    } catch (err) {
      if (err?.name === "AbortError") throw err;
      const networkErr = new Error(
        "Unable to reach RecipeBot backend server. Using offline cached recipe data where available."
      );
      networkErr.isNetworkError = true;
      networkErr.cause = err;
      throw networkErr;
    }

    let data = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }

    if (!res.ok) {
      const msg =
        data?.error ||
        (res.status >= 502
          ? "Backend server is waking up or temporarily unavailable. Please try again in a few seconds."
          : `Request failed with status ${res.status}`);
      const apiErr = new Error(msg);
      apiErr.status = res.status;
      apiErr.code = data?.code || "API_ERROR";
      apiErr.details = data?.details;
      // Treat 502/503/504 gateway errors or missing local /api proxy 404 as offline-cache eligible for GET/suggest reads
      apiErr.isNetworkError = res.status >= 502 || (res.status === 404 && baseUrl === "/api");
      throw apiErr;
    }

    if (!data || typeof data !== "object") {
      const parseErr = new Error(
        "Backend returned an invalid response. Check Settings -> Backend API Endpoint URL."
      );
      parseErr.code = "API_INVALID_RESPONSE";
      parseErr.isNetworkError = true;
      throw parseErr;
    }

    return data;
  })();

  if (method === "GET" && !options.signal) {
    inFlightGets.set(url, exec);
    try {
      return await exec;
    } finally {
      inFlightGets.delete(url);
    }
  }

  return exec;
}

export const api = {
  async getHealth() {
    return request("/health");
  },

  async getIngredients(params = {}) {
    const qs = new URLSearchParams();
    if (params.search) qs.set("search", params.search);
    if (params.indian) qs.set("indian", "1");
    const suffix = qs.toString() ? `?${qs}` : "";

    try {
      const data = await request(`/ingredients${suffix}`);
      if (!suffix) writeCache(STORAGE_KEYS.INGREDIENTS, data.ingredients);
      return data;
    } catch (err) {
      if (err.isNetworkError) {
        const cached = readCache(STORAGE_KEYS.INGREDIENTS, []);
        if (cached.length) return { ingredients: cached, offline: true };
      }
      throw err;
    }
  },

  async getRecipes(params = {}) {
    const qs = new URLSearchParams();
    if (params.search) qs.set("search", params.search);
    if (params.cuisine && params.cuisine !== "all") qs.set("cuisine", params.cuisine);
    if (params.dietary && params.dietary !== "all") qs.set("dietary", params.dietary);
    if (params.max_time) qs.set("max_time", String(params.max_time));
    if (params.popular) qs.set("popular", "1");
    if (params.limit) qs.set("limit", String(params.limit));
    const suffix = qs.toString() ? `?${qs}` : "";

    try {
      const data = await request(`/recipes${suffix}`);
      const isUnfiltered =
        !params.search &&
        (!params.cuisine || params.cuisine === "all") &&
        (!params.dietary || params.dietary === "all") &&
        !params.max_time &&
        !params.popular;
      if (isUnfiltered && Array.isArray(data?.recipes)) {
        writeCache(STORAGE_KEYS.RECIPES, data.recipes);
      }
      return data;
    } catch (err) {
      if (err.isNetworkError) {
        const cached = readCache(STORAGE_KEYS.RECIPES, []);
        if (cached.length) {
          const matched = matchRecipesLocally(cached, {
            ingredients: [],
            dietary_preference: params.dietary || "all",
            allergies: params.allergies || [],
            cuisine: params.cuisine || "all",
            max_prep_time: params.max_time ? Number(params.max_time) : null,
            search_query: params.search || "",
          });
          return { recipes: matched, total: matched.length, offline: true };
        }
      }
      throw err;
    }
  },

  async getRecipeDetail(id, trackView = true, signal = undefined) {
    try {
      return await request(`/recipes/${id}?track_view=${trackView ? "1" : "0"}`, { signal });
    } catch (err) {
      if (err.isNetworkError) {
        const cached = readCache(STORAGE_KEYS.RECIPES, []);
        const found = cached.find((r) => r.id === Number(id));
        if (found) return { recipe: found, offline: true };
      }
      throw err;
    }
  },

  async suggestRecipes(payload, signal = undefined) {
    try {
      return await request("/suggest", {
        method: "POST",
        body: JSON.stringify(payload),
        signal,
      });
    } catch (err) {
      if (err.isNetworkError) {
        const cached = readCache(STORAGE_KEYS.RECIPES, []);
        if (cached.length) {
          const matched = matchRecipesLocally(cached, payload);
          return { recipes: matched, count: matched.length, source: "offline-cache", offline: true };
        }
      }
      throw err;
    }
  },

  async generateAIRecipe(payload) {
    return request("/ai-recipe", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async saveAIRecipe(recipe) {
    return request("/recipes/save-ai", {
      method: "POST",
      body: JSON.stringify(recipe),
    });
  },

  async chat(payload, signal = undefined) {
    return request("/chat", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    });
  },

  async rateRecipe(recipeId, rating, review = "") {
    return request(`/recipes/${recipeId}/rating`, {
      method: "POST",
      body: JSON.stringify({ rating, review }),
    });
  },

  async getRecentlyViewed() {
    try {
      const data = await request("/recently-viewed");
      writeCache(STORAGE_KEYS.RECENT, data.recipes);
      return data;
    } catch (err) {
      if (err.isNetworkError) {
        return { recipes: readCache(STORAGE_KEYS.RECENT, []), offline: true };
      }
      throw err;
    }
  },

  async getFavorites() {
    try {
      const data = await request("/favorites");
      writeCache(STORAGE_KEYS.FAVORITES, data.favorites);
      return data;
    } catch (err) {
      if (err.isNetworkError) {
        return { favorites: readCache(STORAGE_KEYS.FAVORITES, []), offline: true };
      }
      throw err;
    }
  },

  async addFavorite(recipeId) {
    return request("/favorites", {
      method: "POST",
      body: JSON.stringify({ recipe_id: recipeId }),
    });
  },

  async removeFavorite(recipeId) {
    return request(`/favorites/${recipeId}`, { method: "DELETE" });
  },

  async getShoppingList() {
    try {
      const data = await request("/shopping-list");
      writeCache(STORAGE_KEYS.SHOPPING, data.items);
      return data;
    } catch (err) {
      if (err.isNetworkError) {
        return { items: readCache(STORAGE_KEYS.SHOPPING, []), offline: true };
      }
      throw err;
    }
  },

  async addShoppingItems(payload) {
    return request("/shopping-list", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateShoppingItem(id, payload) {
    return request(`/shopping-list/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  async deleteShoppingItem(id) {
    return request(`/shopping-list/${id}`, { method: "DELETE" });
  },

  async getProfile() {
    try {
      const data = await request("/profile");
      writeCache(STORAGE_KEYS.PROFILE, data.profile);
      return data;
    } catch (err) {
      if (err.isNetworkError) {
        const cached = readCache(STORAGE_KEYS.PROFILE, null);
        if (cached) return { profile: cached, offline: true };
      }
      throw err;
    }
  },

  async updateProfile(payload) {
    const data = await request("/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    writeCache(STORAGE_KEYS.PROFILE, data.profile);
    return data;
  },

  async compareRecipeIngredients(recipeId, availableIngredients = [], signal = undefined) {
    try {
      return await request(`/recipes/${recipeId}/compare`, {
        method: "POST",
        body: JSON.stringify({ available_ingredients: availableIngredients }),
        signal,
      });
    } catch (err) {
      if (err.isNetworkError) {
        const cached = readCache(STORAGE_KEYS.RECIPES, []);
        const found = cached.find((r) => r.id === Number(recipeId));
        if (found) return compareRecipeLocally(found, availableIngredients);
      }
      throw err;
    }
  },

  async adaptRecipe(recipeId, availableIngredients = []) {
    return request(`/recipes/${recipeId}/adapt`, {
      method: "POST",
      body: JSON.stringify({ available_ingredients: availableIngredients }),
    });
  },

  async getCookingProgress(recipeId) {
    const allLocal = readCache(STORAGE_KEYS.COOKING_PROGRESS, {});
    try {
      const data = await request(`/cooking-progress/${recipeId}`);
      if (data?.progress) {
        writeCache(STORAGE_KEYS.COOKING_PROGRESS, {
          ...allLocal,
          [recipeId]: data.progress,
        });
      }
      return data;
    } catch {
      const local = allLocal[recipeId] || {
        recipe_id: recipeId,
        current_step: 0,
        completed_steps: [],
        is_completed: false,
      };
      return { progress: local, offline: true };
    }
  },

  async saveCookingProgress(recipeId, payload) {
    const allLocal = readCache(STORAGE_KEYS.COOKING_PROGRESS, {});
    const updatedLocal = {
      recipe_id: recipeId,
      current_step: payload.current_step ?? 0,
      completed_steps: payload.completed_steps || [],
      is_completed: Boolean(payload.is_completed),
    };
    writeCache(STORAGE_KEYS.COOKING_PROGRESS, { ...allLocal, [recipeId]: updatedLocal });
    try {
      return await request(`/cooking-progress/${recipeId}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
    } catch {
      return { progress: updatedLocal, offline: true };
    }
  },

  async completeCookingProgress(recipeId) {
    const allLocal = readCache(STORAGE_KEYS.COOKING_PROGRESS, {});
    const nextLocal = {
      ...(allLocal[recipeId] || {}),
      recipe_id: recipeId,
      is_completed: true,
    };
    writeCache(STORAGE_KEYS.COOKING_PROGRESS, { ...allLocal, [recipeId]: nextLocal });
    try {
      return await request(`/cooking-progress/${recipeId}/complete`, { method: "POST" });
    } catch {
      return { progress: nextLocal, offline: true };
    }
  },
};
