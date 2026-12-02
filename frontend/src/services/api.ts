
const API_BASE_URL = "http://127.0.0.1:8000";

// Generic API request helper
async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, options);

  if (!response.ok) {
    let message = `API request failed (${response.status})`;

    try {
      const errorData = await response.json();
      message = errorData.detail
        ? typeof errorData.detail === "string"
          ? errorData.detail
          : JSON.stringify(errorData.detail)
        : message;
    } catch {
      // Keep the default error message if the response is not JSON.
    }

    throw new Error(message);
  }

  return response.json() as Promise<T>;
}

// JSON request helper
function postJSON<T>(endpoint: string, data: unknown): Promise<T> {
  return apiRequest<T>(endpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });
}

// Multipart upload helper
function uploadFile<T>(
  endpoint: string,
  file: File,
  extraFields?: Record<string, string>
): Promise<T> {
  const formData = new FormData();
  formData.append("file", file);

  if (extraFields) {
    Object.entries(extraFields).forEach(([key, value]) => {
      formData.append(key, value);
    });
  }

  return apiRequest<T>(endpoint, {
    method: "POST",
    body: formData,
  });
}

// Backend health
export async function checkBackendConnection(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/health`);
    return response.ok;
  } catch {
    return false;
  }
}

export async function getBackendHealth(): Promise<Record<string, unknown>> {
  return apiRequest("/api/health");
}

// Food recognition
export function analyzeFoodImage(
  file: File,
  notes?: string
): Promise<any> {
  return uploadFile("/api/food-recognition/analyze", file, {
    ...(notes ? { notes } : {}),
  });
}

export function getRecentRecognitions(limit = 10): Promise<any[]> {
  return apiRequest(`/api/food-recognition/recent?limit=${limit}`);
}

// Nutrition
export interface NutritionItem {
  name: string;
  quantity?: number;
  portion_grams?: number | null;
  portion_description?: string | null;
}

export interface NutritionRequest {
  items: NutritionItem[];
  meal_title?: string | null;
}

export function estimateNutrition(
  data: NutritionRequest
): Promise<any> {
  return postJSON("/api/nutrition/estimate", data);
}

export function getRecentNutrition(limit = 10): Promise<any[]> {
  return apiRequest(`/api/nutrition/recent?limit=${limit}`);
}

// Freshness
export function analyzeFreshness(file: File): Promise<any> {
  return uploadFile("/api/freshness/analyze", file);
}

export function getRecentFreshness(limit = 10): Promise<any[]> {
  return apiRequest(`/api/freshness/recent?limit=${limit}`);
}

// Hygiene
export function analyzeHygieneImage(file: File): Promise<any> {
  return uploadFile("/api/hygiene/analyze-image", file);
}

export function analyzeHygieneVideo(file: File): Promise<any> {
  return uploadFile("/api/hygiene/analyze-video", file);
}

export function getRecentHygiene(limit = 10): Promise<any[]> {
  return apiRequest(`/api/hygiene/recent?limit=${limit}`);
}

export function getHygieneReport(analysisId: number): Promise<any> {
  return apiRequest(`/api/hygiene/${analysisId}`);
}

// Smart Kitchen / Recipe generation
export interface RecipeRequest {
  ingredients: string[];
  servings?: number;
  dietary_preferences?: string[];
  cuisine?: string | null;
  max_cooking_time_minutes?: number | null;
  additional_instructions?: string | null;
}

export function generateRecipe(data: RecipeRequest): Promise<any> {
  return postJSON("/api/recipes/generate", data);
}
// Temperature Monitoring
export interface TemperatureRecordRequest {
  food_name: string;
  category:
    | "refrigerated"
    | "animal_origin_refrigerated"
    | "frozen"
    | "hot_hold_vegetarian"
    | "hot_hold_non_vegetarian";
  temperature_c: number;
  location?: string;
  notes?: string;
}

export function createTemperatureRecord(
  data: TemperatureRecordRequest
): Promise<any> {
  return postJSON("/api/temperature/records", data);
}

export function getTemperatureRecords(limit = 20): Promise<any> {
  return apiRequest(`/api/temperature/records?limit=${limit}`);
}
export interface InventoryCreateRequest {
  food_name: string;
  category: string;
  quantity: number;
  unit: string;
  purchase_date?: string | null;
  expiry_date: string;
  storage_location?: string | null;
  notes?: string | null;
}

export function createInventoryItem(
  data: InventoryCreateRequest
): Promise<any> {
  return postJSON("/api/inventory/", data);
}

export function getInventoryItems(): Promise<any> {
  return apiRequest("/api/inventory/");
}

export function deleteInventoryItem(id: number): Promise<any> {
  return apiRequest(`/api/inventory/${id}`, {
    method: "DELETE",
  });
}
export function getInventoryRecipeRecommendation(
  days: number = 7
): Promise<any> {
  return apiRequest(
    `/api/recipes/recommendations?days=${days}`
  );
}

// Meal Planner

export interface MealPlanRequest {
  days: number;
  servings: number;
  dietary_preferences: string[];
  cuisine?: string | null;
  max_cooking_time_minutes?: number | null;
  meals_per_day: number;
  additional_instructions?: string | null;
}

export interface PlannedMeal {
  meal_type: string;
  title: string;
  description: string;
  ingredients: string[];
  preparation_time_minutes: number;
  cooking_time_minutes: number;
  instructions: string[];
  dietary_notes: string[];
}

export interface MealPlanDay {
  day: number;
  day_name: string;
  meals: PlannedMeal[];
}

export interface MealPlanResponse {
  plan_title: string;
  total_days: number;
  servings: number;
  dietary_preferences: string[];
  cuisine?: string | null;
  days: MealPlanDay[];
  summary?: string | null;
  model_used?: string | null;
  analysis_id?: number | null;
  disclaimer?: string | null;
}

export function generateMealPlan(
  data: MealPlanRequest
): Promise<MealPlanResponse> {
  return postJSON("/api/meal-planner/generate", data);
}

export function getSavedMealPlans(
  limit = 20
): Promise<MealPlanResponse[]> {
  return apiRequest(`/api/meal-planner/?limit=${limit}`);
}

export function getMealPlanById(
  planId: number
): Promise<MealPlanResponse> {
  return apiRequest(`/api/meal-planner/${planId}`);
}

export function deleteMealPlan(
  planId: number
): Promise<{ message: string; id: number }> {
  return apiRequest(`/api/meal-planner/${planId}`, {
    method: "DELETE",
  });
}
