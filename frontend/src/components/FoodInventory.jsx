
import { useEffect, useState } from "react";
import {
  Plus,
  Trash2,
  RefreshCw,
  Package,
  AlertTriangle,
  CheckCircle,
  CalendarDays,
  ChefHat,
  Clock,
  Utensils,
  Sparkles,
} from "lucide-react";

import {
  createInventoryItem,
  getInventoryItems,
  deleteInventoryItem,
  getInventoryRecipeRecommendation,
} from "../services/api";

import "./FoodInventory.css";

const initialForm = {
  food_name: "",
  category: "Dairy",
  quantity: "",
  unit: "Kg",
  purchase_date: "",
  expiry_date: "",
  storage_location: "",
  notes: "",
};

function FoodInventory() {
  const [form, setForm] = useState(initialForm);
  const [items, setItems] = useState([]);

  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [recipe, setRecipe] = useState(null);
  const [recipeLoading, setRecipeLoading] = useState(false);
  const [recipeError, setRecipeError] = useState("");

  const loadInventory = async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getInventoryItems();
      setItems(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || "Failed to load inventory.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInventory();
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    setSaving(true);
    setError("");
    setMessage("");

    try {
      const payload = {
        ...form,
        quantity: Number(form.quantity),
        purchase_date: form.purchase_date || null,
        storage_location: form.storage_location || null,
        notes: form.notes || null,
      };

      await createInventoryItem(payload);

      setForm(initialForm);
      setMessage("Food item added successfully.");

      await loadInventory();
    } catch (err) {
      setError(err.message || "Failed to add food item.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Are you sure you want to delete this item?")) {
      return;
    }

    try {
      setError("");
      setMessage("");

      await deleteInventoryItem(id);

      setMessage("Inventory item deleted successfully.");

      if (recipe) {
        setRecipe(null);
      }

      await loadInventory();
    } catch (err) {
      setError(err.message || "Failed to delete inventory item.");
    }
  };

  const getExpiryStatus = (expiryDate) => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const expiry = new Date(`${expiryDate}T00:00:00`);

    const difference = Math.ceil(
      (expiry - today) / (1000 * 60 * 60 * 24)
    );

    if (difference < 0) {
      return { label: "Expired", type: "expired" };
    }

    if (difference <= 7) {
      return { label: "Expiring Soon", type: "warning" };
    }

    return { label: "Fresh", type: "safe" };
  };

  const expiringCount = items.filter(
    (item) => getExpiryStatus(item.expiry_date).type === "warning"
  ).length;

  const expiredCount = items.filter(
    (item) => getExpiryStatus(item.expiry_date).type === "expired"
  ).length;

  const handleRecipeRecommendation = async () => {
    setRecipeLoading(true);
    setRecipeError("");
    setRecipe(null);

    try {
      const response = await getInventoryRecipeRecommendation(7);

      if (!response?.recipe) {
        throw new Error("No recipe was returned by the server.");
      }

      setRecipe(response);
    } catch (err) {
      setRecipeError(
        err.message || "Unable to generate a recipe recommendation."
      );
    } finally {
      setRecipeLoading(false);
    }
  };

  return (
    <div className="inventory-page">
      <div className="inventory-header">
        <div>
          <h1>Food Inventory Management</h1>
          <p>Track food stock, quantities, and expiry dates.</p>
        </div>

        <button
          className="inventory-refresh"
          onClick={loadInventory}
          disabled={loading}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      <div className="inventory-stats">
        <div className="inventory-stat-card">
          <Package size={25} />
          <div>
            <span>Total Items</span>
            <h2>{items.length}</h2>
          </div>
        </div>

        <div className="inventory-stat-card warning-stat">
          <AlertTriangle size={25} />
          <div>
            <span>Expiring Soon</span>
            <h2>{expiringCount}</h2>
          </div>
        </div>

        <div className="inventory-stat-card expired-stat">
          <CalendarDays size={25} />
          <div>
            <span>Expired Items</span>
            <h2>{expiredCount}</h2>
          </div>
        </div>

        <div className="inventory-stat-card safe-stat">
          <CheckCircle size={25} />
          <div>
            <span>Fresh Items</span>
            <h2>
              {items.length - expiringCount - expiredCount}
            </h2>
          </div>
        </div>
      </div>

      {/* Inventory Recipe Recommendations */}
      <div className="inventory-form-card">
        <div className="inventory-recipe-heading">
          <div>
            <h2>
              <ChefHat size={22} />
              Smart Recipe Recommendations
            </h2>

            <p>
              Generate recipes using unexpired food items
              approaching their expiry dates.
            </p>
          </div>

          <Sparkles size={30} />
        </div>

        <button
          type="button"
          className="inventory-submit"
          onClick={handleRecipeRecommendation}
          disabled={recipeLoading}
        >
          <Utensils size={18} />
          {recipeLoading
            ? "Generating Recipe..."
            : "Recommend Recipes"}
        </button>

        {recipeError && (
          <div className="inventory-error">
            {recipeError}
          </div>
        )}

        {recipe && (
          <div className="inventory-recipe-result">
            <div className="inventory-recipe-title">
              <div>
                <span className="inventory-recipe-label">
                  AI RECOMMENDED RECIPE
                </span>

                <h3>{recipe.recipe.title}</h3>

                <p>{recipe.recipe.description}</p>
              </div>
            </div>

            <div className="inventory-recipe-meta">
              <span>
                <Clock size={16} />
                {recipe.recipe.total_time_minutes} minutes
              </span>

              <span>
                <Utensils size={16} />
                {recipe.recipe.servings} servings
              </span>

              <span>
                Difficulty: {recipe.recipe.difficulty}
              </span>
            </div>

            <div className="inventory-recipe-section">
              <h4>Ingredients</h4>

              <ul>
                {recipe.recipe.ingredients.map((ingredient, index) => (
                  <li key={index}>
                    <strong>{ingredient.name}</strong>
                    {" — "}
                    {ingredient.quantity}

                    {ingredient.notes && (
                      <span> ({ingredient.notes})</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>

            <div className="inventory-recipe-section">
              <h4>Preparation Instructions</h4>

              <ol>
                {recipe.recipe.instructions.map((step, index) => (
                  <li key={index}>
                    {step.instruction}
                  </li>
                ))}
              </ol>
            </div>

            {recipe.recipe.safety_tips?.length > 0 && (
              <div className="inventory-recipe-section">
                <h4>Food Safety Tips</h4>

                <ul>
                  {recipe.recipe.safety_tips.map((tip, index) => (
                    <li key={index}>{tip}</li>
                  ))}
                </ul>
              </div>
            )}

            <p className="inventory-recipe-disclaimer">
              {recipe.disclaimer}
            </p>

            <small>
              Analysis ID: {recipe.analysis_id}
              {" | "}
              AI Model: {recipe.model_used}
            </small>
          </div>
        )}
      </div>

      {/* Add Inventory Form */}
      <div className="inventory-form-card">
        <h2>
          <Plus size={21} />
          Add Food Inventory
        </h2>

        <form onSubmit={handleSubmit}>
          <div className="inventory-form-grid">
            <div className="inventory-field">
              <label>Food Name *</label>
              <input
                name="food_name"
                value={form.food_name}
                onChange={handleChange}
                placeholder="e.g. Milk"
                required
              />
            </div>

            <div className="inventory-field">
              <label>Category *</label>
              <select
                name="category"
                value={form.category}
                onChange={handleChange}
                required
              >
                <option>Dairy</option>
                <option>Vegetables</option>
                <option>Fruits</option>
                <option>Meat</option>
                <option>Seafood</option>
                <option>Grains</option>
                <option>Beverages</option>
                <option>Other</option>
              </select>
            </div>

            <div className="inventory-field">
              <label>Quantity *</label>
              <input
                type="number"
                name="quantity"
                value={form.quantity}
                onChange={handleChange}
                min="0.01"
                step="any"
                placeholder="e.g. 2"
                required
              />
            </div>

            <div className="inventory-field">
              <label>Unit *</label>
              <select
                name="unit"
                value={form.unit}
                onChange={handleChange}
              >
                <option>Kg</option>
                <option>Grams</option>
                <option>Litres</option>
                <option>Millilitres</option>
                <option>Pieces</option>
                <option>Packets</option>
                <option>Boxes</option>
              </select>
            </div>

            <div className="inventory-field">
              <label>Purchase Date</label>
              <input
                type="date"
                name="purchase_date"
                value={form.purchase_date}
                onChange={handleChange}
              />
            </div>

            <div className="inventory-field">
              <label>Expiry Date *</label>
              <input
                type="date"
                name="expiry_date"
                value={form.expiry_date}
                onChange={handleChange}
                required
              />
            </div>

            <div className="inventory-field">
              <label>Storage Location</label>
              <input
                name="storage_location"
                value={form.storage_location}
                onChange={handleChange}
                placeholder="e.g. Refrigerator"
              />
            </div>

            <div className="inventory-field">
              <label>Notes</label>
              <input
                name="notes"
                value={form.notes}
                onChange={handleChange}
                placeholder="Additional information"
              />
            </div>
          </div>

          <button
            type="submit"
            className="inventory-submit"
            disabled={saving}
          >
            <Plus size={18} />
            {saving ? "Saving..." : "Add Inventory"}
          </button>
        </form>
      </div>

      {error && (
        <div className="inventory-error">{error}</div>
      )}

      {message && (
        <div className="inventory-success">{message}</div>
      )}

      {/* Inventory Records */}
      <div className="inventory-table-card">
        <div className="inventory-table-header">
          <h2>Food Inventory Records</h2>
          <span>{items.length} records</span>
        </div>

        {loading ? (
          <p className="inventory-empty">
            Loading inventory...
          </p>
        ) : items.length === 0 ? (
          <p className="inventory-empty">
            No inventory records found.
          </p>
        ) : (
          <div className="inventory-table-wrapper">
            <table className="inventory-table">
              <thead>
                <tr>
                  <th>Food</th>
                  <th>Category</th>
                  <th>Quantity</th>
                  <th>Expiry Date</th>
                  <th>Storage</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {items.map((item) => {
                  const status = getExpiryStatus(item.expiry_date);

                  return (
                    <tr key={item.id}>
                      <td>{item.food_name}</td>
                      <td>{item.category}</td>
                      <td>
                        {item.quantity} {item.unit}
                      </td>
                      <td>{item.expiry_date}</td>
                      <td>{item.storage_location || "-"}</td>
                      <td>
                        <span
                          className={`inventory-status ${status.type}`}
                        >
                          {status.label}
                        </span>
                      </td>
                      <td>
                        <button
                          className="inventory-delete"
                          onClick={() => handleDelete(item.id)}
                          title="Delete item"
                        >
                          <Trash2 size={17} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default FoodInventory;
