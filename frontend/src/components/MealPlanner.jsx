
import { useEffect, useState } from "react";
import {
  generateMealPlan,
  getSavedMealPlans,
  getMealPlanById,
  deleteMealPlan,
} from "../services/api";
import "./MealPlanner.css";

const DIETARY_OPTIONS = [
  "Vegetarian",
  "Vegan",
  "High Protein",
  "Low Carb",
  "Gluten Free",
  "Dairy Free",
  "Keto",
];

const CUISINES = [
  "Indian",
  "Italian",
  "Chinese",
  "Mexican",
  "Mediterranean",
  "Thai",
  "Any",
];

function MealPlanner() {
  const [form, setForm] = useState({
    days: 7,
    servings: 2,
    meals_per_day: 3,
    cuisine: "Indian",
    dietary_preferences: ["Vegetarian"],
    max_cooking_time_minutes: 45,
    additional_instructions: "",
  });

  const [mealPlan, setMealPlan] = useState(null);
  const [savedPlans, setSavedPlans] = useState([]);
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    loadSavedPlans();
  }, []);

  const loadSavedPlans = async () => {
    setHistoryLoading(true);

    try {
      const plans = await getSavedMealPlans();
      setSavedPlans(plans);
    } catch (err) {
      console.error("Could not load saved meal plans:", err);
    } finally {
      setHistoryLoading(false);
    }
  };

  const updateField = (field, value) => {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const toggleDietaryPreference = (preference) => {
    setForm((previous) => {
      const selected = previous.dietary_preferences;

      return {
        ...previous,
        dietary_preferences: selected.includes(preference)
          ? selected.filter((item) => item !== preference)
          : [...selected, preference],
      };
    });
  };

  const handleGenerate = async (event) => {
    event.preventDefault();

    setLoading(true);
    setError("");
    setMessage("");
    setMealPlan(null);

    try {
      const result = await generateMealPlan({
        ...form,
        cuisine: form.cuisine === "Any" ? null : form.cuisine,
        max_cooking_time_minutes: Number(
          form.max_cooking_time_minutes
        ),
        days: Number(form.days),
        servings: Number(form.servings),
        meals_per_day: Number(form.meals_per_day),
      });

      setMealPlan(result);
      setMessage("Your meal plan was generated and saved successfully.");

      await loadSavedPlans();
    } catch (err) {
      setError(err.message || "Failed to generate meal plan.");
    } finally {
      setLoading(false);
    }
  };

  const handleViewPlan = async (planId) => {
    setError("");
    setMessage("");
    setLoading(true);

    try {
      const result = await getMealPlanById(planId);
      setMealPlan(result);

      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    } catch (err) {
      setError(err.message || "Could not load this meal plan.");
    } finally {
      setLoading(false);
    }
  };

  const handleDeletePlan = async (planId) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete this meal plan?"
    );

    if (!confirmed) return;

    setError("");
    setMessage("");

    try {
      await deleteMealPlan(planId);

      if (mealPlan?.analysis_id === planId) {
        setMealPlan(null);
      }

      setMessage("Meal plan deleted successfully.");
      await loadSavedPlans();
    } catch (err) {
      setError(err.message || "Could not delete meal plan.");
    }
  };

  const formatTime = (minutes) => {
    if (!minutes) return "Not specified";
    return `${minutes} min`;
  };

  return (
    <div className="meal-planner">
      <div className="mp-header">
        <div>
          <span className="mp-eyebrow">FOODVERSE AI</span>
          <h1>AI Meal Planner</h1>
          <p>
            Plan balanced meals for your week with the power
            of artificial intelligence.
          </p>
        </div>

        <div className="mp-header-icon">🍽️</div>
      </div>

      {error && (
        <div className="mp-alert mp-error">
          {error}
        </div>
      )}

      {message && (
        <div className="mp-alert mp-success">
          {message}
        </div>
      )}

      <section className="mp-config-card">
        <div className="mp-section-heading">
          <div>
            <span className="mp-step">01</span>
            <h2>Configure Your Meal Plan</h2>
          </div>
          <p>Customize your preferences below.</p>
        </div>

        <form onSubmit={handleGenerate}>
          <div className="mp-form-grid">
            <label>
              Plan Duration
              <select
                value={form.days}
                onChange={(e) =>
                  updateField("days", Number(e.target.value))
                }
              >
                <option value={1}>1 Day</option>
                <option value={3}>3 Days</option>
                <option value={5}>5 Days</option>
                <option value={7}>7 Days</option>
                <option value={14}>14 Days</option>
              </select>
            </label>

            <label>
              Servings
              <input
                type="number"
                min="1"
                max="20"
                value={form.servings}
                onChange={(e) =>
                  updateField("servings", Number(e.target.value))
                }
              />
            </label>

            <label>
              Meals Per Day
              <select
                value={form.meals_per_day}
                onChange={(e) =>
                  updateField(
                    "meals_per_day",
                    Number(e.target.value)
                  )
                }
              >
                <option value={1}>1 Meal</option>
                <option value={2}>2 Meals</option>
                <option value={3}>3 Meals</option>
                <option value={4}>4 Meals</option>
                <option value={5}>5 Meals</option>
                <option value={6}>6 Meals</option>
              </select>
            </label>

            <label>
              Preferred Cuisine
              <select
                value={form.cuisine}
                onChange={(e) =>
                  updateField("cuisine", e.target.value)
                }
              >
                {CUISINES.map((cuisine) => (
                  <option key={cuisine} value={cuisine}>
                    {cuisine}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Maximum Cooking Time
              <select
                value={form.max_cooking_time_minutes}
                onChange={(e) =>
                  updateField(
                    "max_cooking_time_minutes",
                    Number(e.target.value)
                  )
                }
              >
                <option value={15}>15 Minutes</option>
                <option value={30}>30 Minutes</option>
                <option value={45}>45 Minutes</option>
                <option value={60}>60 Minutes</option>
                <option value={90}>90 Minutes</option>
              </select>
            </label>
          </div>

          <div className="mp-diet-section">
            <h3>Dietary Preferences</h3>

            <div className="mp-diet-options">
              {DIETARY_OPTIONS.map((preference) => (
                <label
                  key={preference}
                  className={`mp-diet-option ${
                    form.dietary_preferences.includes(preference)
                      ? "selected"
                      : ""
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={form.dietary_preferences.includes(
                      preference
                    )}
                    onChange={() =>
                      toggleDietaryPreference(preference)
                    }
                  />
                  <span>{preference}</span>
                </label>
              ))}
            </div>
          </div>

          <label className="mp-instructions-label">
            Additional Instructions
            <textarea
              rows="3"
              maxLength={1000}
              placeholder="Example: Avoid expensive ingredients, include seasonal vegetables..."
              value={form.additional_instructions}
              onChange={(e) =>
                updateField(
                  "additional_instructions",
                  e.target.value
                )
              }
            />
          </label>

          <button
            type="submit"
            className="mp-generate-btn"
            disabled={loading}
          >
            {loading ? (
              <>
                <span className="mp-spinner" />
                Generating Meal Plan...
              </>
            ) : (
              <>✨ Generate My Meal Plan</>
            )}
          </button>
        </form>
      </section>

      {mealPlan && (
        <section className="mp-results">
          <div className="mp-result-header">
            <div>
              <span className="mp-step">02</span>
              <h2>{mealPlan.plan_title}</h2>
              <p>
                {mealPlan.total_days} days · {mealPlan.servings} servings
                · {mealPlan.cuisine || "Mixed cuisine"}
              </p>
            </div>

            <span className="mp-ai-badge">AI GENERATED</span>
          </div>

          {mealPlan.days?.map((day) => (
            <article className="mp-day-card" key={day.day}>
              <div className="mp-day-heading">
                <div>
                  <span>DAY {day.day}</span>
                  <h3>{day.day_name}</h3>
                </div>
                <span className="mp-meal-count">
                  {day.meals.length} Meals
                </span>
              </div>

              <div className="mp-meals-grid">
                {day.meals.map((meal, index) => (
                  <div
                    className="mp-meal-card"
                    key={`${day.day}-${index}`}
                  >
                    <div className="mp-meal-type">
                      {meal.meal_type}
                    </div>

                    <h4>{meal.title}</h4>

                    {meal.description && (
                      <p className="mp-meal-description">
                        {meal.description}
                      </p>
                    )}

                    <div className="mp-time-info">
                      <span>
                        🕒 Prep:{" "}
                        {formatTime(
                          meal.preparation_time_minutes
                        )}
                      </span>
                      <span>
                        🔥 Cook:{" "}
                        {formatTime(meal.cooking_time_minutes)}
                      </span>
                    </div>

                    <div className="mp-meal-details">
                      <h5>Ingredients</h5>
                      <ul>
                        {meal.ingredients.map((ingredient, i) => (
                          <li key={i}>{ingredient}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="mp-meal-details">
                      <h5>Instructions</h5>
                      <ol>
                        {meal.instructions.map((instruction, i) => (
                          <li key={i}>
                            {instruction.replace(/^#+\s*/, "")}
                          </li>
                        ))}
                      </ol>
                    </div>

                    {meal.dietary_notes?.length > 0 && (
                      <div className="mp-dietary-notes">
                        <h5>💡 Dietary Notes</h5>
                        {meal.dietary_notes.map((note, i) => (
                          <p key={i}>{note}</p>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </article>
          ))}

          {mealPlan.disclaimer && (
            <p className="mp-disclaimer">
              {mealPlan.disclaimer}
            </p>
          )}

          <p className="mp-model-info">
            Generated using {mealPlan.model_used || "AI"} ·
            Plan ID: {mealPlan.analysis_id ?? "N/A"}
          </p>
        </section>
      )}

      <section className="mp-history-section">
        <div className="mp-section-heading">
          <div>
            <span className="mp-step">03</span>
            <h2>Saved Meal Plans</h2>
          </div>
          <button
            className="mp-refresh-btn"
            onClick={loadSavedPlans}
            disabled={historyLoading}
          >
            ↻ Refresh
          </button>
        </div>

        {historyLoading ? (
          <p className="mp-empty">Loading saved meal plans...</p>
        ) : savedPlans.length === 0 ? (
          <p className="mp-empty">
            No saved meal plans yet. Generate your first plan above.
          </p>
        ) : (
          <div className="mp-history-list">
            {savedPlans.map((plan) => (
              <div
                className="mp-history-item"
                key={plan.analysis_id}
              >
                <div className="mp-history-icon">📅</div>

                <div className="mp-history-info">
                  <h3>{plan.plan_title}</h3>
                  <p>
                    {plan.total_days} days · {plan.servings} servings
                    · {plan.cuisine || "Mixed cuisine"}
                  </p>
                  <span>
                    Plan #{plan.analysis_id}
                  </span>
                </div>

                <div className="mp-history-actions">
                  <button
                    className="mp-view-btn"
                    onClick={() =>
                      handleViewPlan(plan.analysis_id)
                    }
                  >
                    View
                  </button>

                  <button
                    className="mp-delete-btn"
                    onClick={() =>
                      handleDeletePlan(plan.analysis_id)
                    }
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default MealPlanner;
