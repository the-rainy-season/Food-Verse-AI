
import React, { useEffect, useState } from 'react'
import {
  generateRecipe,
  getInventoryItems,
  getInventoryRecipeRecommendation
} from '../services/api'
import './SmartKitchen.css'

function SmartKitchen() {
  const [ingredients, setIngredients] = useState([])
  const [inventory, setInventory] = useState([])
  const [ingredientInput, setIngredientInput] = useState('')

  const [servings, setServings] = useState(2)
  const [cuisine, setCuisine] = useState('')
  const [dietaryPreferences, setDietaryPreferences] = useState('')
  const [maxCookingTime, setMaxCookingTime] = useState('')

  const [recipeResult, setRecipeResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [inventoryLoading, setInventoryLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    loadInventory()
  }, [])

  const loadInventory = async () => {
    setInventoryLoading(true)

    try {
      const data = await getInventoryItems()
      setInventory(Array.isArray(data) ? data : data.items || [])
    } catch (err) {
      setError(err.message || 'Unable to load inventory.')
    } finally {
      setInventoryLoading(false)
    }
  }

  const addIngredient = () => {
    const value = ingredientInput.trim()

    if (!value) return

    const exists = ingredients.some(
      item => item.toLowerCase() === value.toLowerCase()
    )

    if (exists) {
      setError('This ingredient has already been added.')
      return
    }

    setIngredients(previous => [...previous, value])
    setIngredientInput('')
    setError('')
    setSuccess(`${value} added successfully.`)
  }

  const removeIngredient = ingredient => {
    setIngredients(previous =>
      previous.filter(item => item !== ingredient)
    )
  }

  const addInventoryIngredient = foodName => {
    const exists = ingredients.some(
      item => item.toLowerCase() === foodName.toLowerCase()
    )

    if (!exists) {
      setIngredients(previous => [...previous, foodName])
      setSuccess(`${foodName} added from inventory.`)
      setError('')
    } else {
      setError(`${foodName} is already in your ingredients.`)
    }
  }

  const handleGenerateRecipe = async () => {
    if (ingredients.length === 0) {
      setError('Please add at least one ingredient.')
      return
    }

    if (!Number.isInteger(Number(servings)) ||
        Number(servings) < 1 ||
        Number(servings) > 20) {
      setError('Servings must be between 1 and 20.')
      return
    }

    if (
      maxCookingTime &&
      (Number(maxCookingTime) < 1 || Number(maxCookingTime) > 600)
    ) {
      setError('Cooking time must be between 1 and 600 minutes.')
      return
    }

    setLoading(true)
    setError('')
    setSuccess('')
    setRecipeResult(null)

    try {
      const response = await generateRecipe({
        ingredients,
        servings: Number(servings),
        dietary_preferences: dietaryPreferences
          .split(',')
          .map(item => item.trim())
          .filter(Boolean),
        cuisine: cuisine.trim() || null,
        max_cooking_time_minutes: maxCookingTime
          ? Number(maxCookingTime)
          : null
      })

      setRecipeResult(response)
      setSuccess('Your AI recipe has been generated.')
    } catch (err) {
      setError(err.message || 'Recipe generation failed.')
    } finally {
      setLoading(false)
    }
  }

  const handleInventoryRecommendation = async () => {
    setLoading(true)
    setError('')
    setSuccess('')
    setRecipeResult(null)

    try {
      const response = await getInventoryRecipeRecommendation(7)
      setRecipeResult(response)
      setSuccess('Your inventory-based recommendation is ready.')
    } catch (err) {
      setError(err.message || 'Unable to generate recommendation.')
    } finally {
      setLoading(false)
    }
  }

  const recipe = recipeResult?.recipe

  return (
    <main className="smart-kitchen">

      {/* PAGE HEADER */}
      <header className="sk-header">
        <div>
          <span className="sk-eyebrow">FOODVERSE AI / INTELLIGENT COOKING</span>
          <h1>Smart Kitchen</h1>
          <p>
            Turn your available ingredients into delicious possibilities.
          </p>
        </div>

        <div className="sk-status">
          <span className="sk-status-dot"></span>
          Backend Connected
        </div>
      </header>

      {/* NOTIFICATIONS */}
      {error && (
        <div className="sk-alert sk-alert-error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="sk-alert sk-alert-success" role="status">
          {success}
        </div>
      )}

      {/* INGREDIENT MANAGER */}
      <section className="sk-panel">
        <div className="sk-section-heading">
          <div>
            <span className="sk-section-label">01 / INGREDIENTS</span>
            <h2>What's in your kitchen?</h2>
            <p>Add ingredients to discover recipes you can prepare.</p>
          </div>

          <span className="sk-count">
            {ingredients.length} Selected
          </span>
        </div>

        <div className="sk-add-row">
          <input
            type="text"
            value={ingredientInput}
            placeholder="Enter ingredient, e.g. Tomato, Milk, Onion..."
            onChange={event => setIngredientInput(event.target.value)}
            onKeyDown={event => {
              if (event.key === 'Enter') addIngredient()
            }}
          />

          <button
            type="button"
            className="sk-button sk-button-primary"
            onClick={addIngredient}
          >
            + Add Ingredient
          </button>
        </div>

        <div className="sk-ingredient-list">
          {ingredients.length === 0 ? (
            <div className="sk-empty-state">
              <span className="sk-empty-icon">🥗</span>
              <p>Your ingredient collection is empty.</p>
              <small>Add ingredients above or select them from your inventory.</small>
            </div>
          ) : (
            ingredients.map(ingredient => (
              <div className="sk-ingredient-chip" key={ingredient}>
                <span>{ingredient}</span>
                <button
                  type="button"
                  aria-label={`Remove ${ingredient}`}
                  onClick={() => removeIngredient(ingredient)}
                >
                  ×
                </button>
              </div>
            ))
          )}
        </div>
      </section>

      {/* FOOD INVENTORY */}
      <section className="sk-panel">
        <div className="sk-section-heading">
          <div>
            <span className="sk-section-label">02 / YOUR STOCK</span>
            <h2>Food Inventory</h2>
            <p>Use ingredients already saved in your FoodVerse inventory.</p>
          </div>

          <button
            type="button"
            className="sk-button sk-button-secondary"
            onClick={loadInventory}
            disabled={inventoryLoading}
          >
            {inventoryLoading ? 'Loading...' : '↻ Refresh'}
          </button>
        </div>

        {inventoryLoading ? (
          <div className="sk-loading">Loading your inventory...</div>
        ) : inventory.length === 0 ? (
          <div className="sk-empty-state">
            <span className="sk-empty-icon">📦</span>
            <p>No saved inventory items found.</p>
            <small>Add food items through Food Inventory to see them here.</small>
          </div>
        ) : (
          <div className="sk-inventory-grid">
            {inventory.map(item => {
              const alreadyAdded = ingredients.some(
                ingredient =>
                  ingredient.toLowerCase() === item.food_name.toLowerCase()
              )

              return (
                <article className="sk-inventory-card" key={item.id}>
                  <div className="sk-food-icon">🍎</div>

                  <div className="sk-food-info">
                    <h3>{item.food_name}</h3>
                    <p>{item.category}</p>
                    <strong>{item.quantity} {item.unit}</strong>
                  </div>

                  <button
                    type="button"
                    className="sk-add-small"
                    disabled={alreadyAdded}
                    onClick={() => addInventoryIngredient(item.food_name)}
                  >
                    {alreadyAdded ? 'Added ✓' : '+ Add'}
                  </button>
                </article>
              )
            })}
          </div>
        )}
      </section>

      {/* RECIPE PREFERENCES */}
      <section className="sk-panel">
        <div className="sk-section-heading">
          <div>
            <span className="sk-section-label">03 / PERSONALIZATION</span>
            <h2>Recipe Preferences</h2>
            <p>Customize the recipe according to your needs.</p>
          </div>
        </div>

        <div className="sk-preferences-grid">
          <div className="sk-field">
            <label htmlFor="sk-servings">Number of Servings</label>
            <select
              id="sk-servings"
              value={servings}
              onChange={event => setServings(Number(event.target.value))}
            >
              {Array.from({ length: 20 }, (_, index) => index + 1).map(number => (
                <option value={number} key={number}>
                  {number} {number === 1 ? 'Person' : 'People'}
                </option>
              ))}
            </select>
          </div>

          <div className="sk-field">
            <label htmlFor="sk-cuisine">Preferred Cuisine</label>
            <select
              id="sk-cuisine"
              value={cuisine}
              onChange={event => setCuisine(event.target.value)}
            >
              <option value="">Any Cuisine</option>
              <option value="Indian">Indian</option>
              <option value="Italian">Italian</option>
              <option value="Chinese">Chinese</option>
              <option value="Mexican">Mexican</option>
              <option value="Thai">Thai</option>
              <option value="Mediterranean">Mediterranean</option>
            </select>
          </div>

          <div className="sk-field">
            <label htmlFor="sk-dietary">Dietary Preferences</label>
            <input
              id="sk-dietary"
              type="text"
              value={dietaryPreferences}
              placeholder="Vegetarian, Vegan, Gluten-free..."
              onChange={event => setDietaryPreferences(event.target.value)}
            />
            <small>Separate multiple preferences with commas.</small>
          </div>

          <div className="sk-field">
            <label htmlFor="sk-time">Maximum Cooking Time</label>
            <div className="sk-time-input">
              <input
                id="sk-time"
                type="number"
                min="1"
                max="600"
                value={maxCookingTime}
                placeholder="30"
                onChange={event => setMaxCookingTime(event.target.value)}
              />
              <span>Minutes</span>
            </div>
          </div>
        </div>
      </section>

      {/* AI RECIPE GENERATOR */}
      <section className="sk-generator">
        <div className="sk-generator-content">
          <span className="sk-section-label">04 / AI POWERED COOKING</span>
          <h2>Let's create something delicious.</h2>
          <p>
            Your ingredients, your preferences, and the intelligence of FoodVerse AI.
          </p>

          <div className="sk-generator-actions">
            <button
              type="button"
              className="sk-button sk-button-generate"
              onClick={handleGenerateRecipe}
              disabled={loading || ingredients.length === 0}
            >
              {loading ? 'Generating Recipe...' : '✦ Generate AI Recipe'}
            </button>

            <button
              type="button"
              className="sk-button sk-button-outline"
              onClick={handleInventoryRecommendation}
              disabled={loading}
            >
              Recommend from Inventory
            </button>
          </div>

          {ingredients.length === 0 && (
            <small>Add at least one ingredient to generate a custom recipe.</small>
          )}

          {loading && (
            <div className="sk-generation-status">
              <span className="sk-spinner"></span>
              FoodVerse AI is preparing your recipe. Please wait...
            </div>
          )}
        </div>
        <div className="sk-generator-decoration">✦</div>
      </section>

      {/* RECIPE RESULTS */}
      {recipe && (
        <section className="sk-panel sk-recipe-result">
          <div className="sk-section-heading">
            <div>
              <span className="sk-section-label">05 / YOUR AI RECIPE</span>
              <h2>{recipe.title}</h2>
              <p>{recipe.description}</p>
            </div>
            <span className="sk-recipe-difficulty">
              {recipe.difficulty}
            </span>
          </div>

          <div className="sk-recipe-stats">
            <div>
              <span>Servings</span>
              <strong>{recipe.servings}</strong>
            </div>
            <div>
              <span>Preparation</span>
              <strong>{recipe.prep_time_minutes} min</strong>
            </div>
            <div>
              <span>Cooking</span>
              <strong>{recipe.cook_time_minutes} min</strong>
            </div>
            <div>
              <span>Resting</span>
              <strong>{recipe.resting_time_minutes} min</strong>
            </div>
            <div>
              <span>Total Time</span>
              <strong>{recipe.total_time_minutes} min</strong>
            </div>
          </div>

          <div className="sk-recipe-columns">
            <div className="sk-recipe-block">
              <h3>Ingredients</h3>
              <ul className="sk-recipe-list">
                {recipe.ingredients?.map((item, index) => (
                  <li key={index}>
                    <strong>{item.name}</strong>
                    <span>{item.quantity}</span>
                    {item.notes && <small>{item.notes}</small>}
                    <small>{item.availability}</small>
                  </li>
                ))}
              </ul>
            </div>

            <div className="sk-recipe-block">
              <h3>Preparation Instructions</h3>
              <ol className="sk-instructions">
                {recipe.instructions?.map(step => (
                  <li key={step.step_number}>
                    <span className="sk-step-number">
                      {step.step_number}
                    </span>
                    <div>
                      <p>{step.instruction}</p>
                      {step.duration_minutes > 0 && (
                        <small>{step.duration_minutes} minutes</small>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          </div>

          {recipe.substitutions?.length > 0 && (
            <div className="sk-recipe-block">
              <h3>Ingredient Substitutions</h3>
              <ul>
                {recipe.substitutions.map((item, index) => (
                  <li key={index}>
                    {typeof item === 'string'
                      ? item
                      : `${item.original || item.ingredient || ''}: ${item.substitute || item.replacement || ''}`}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {recipe.dietary_notes?.length > 0 && (
            <div className="sk-recipe-block">
              <h3>Dietary Notes</h3>
              <ul>
                {recipe.dietary_notes.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          {recipe.safety_tips?.length > 0 && (
            <div className="sk-safety-block">
              <h3>Food Safety Tips</h3>
              <ul>
                {recipe.safety_tips.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="sk-recipe-footer">
            <span>AI Model: {recipeResult.model_used || 'Not specified'}</span>
            <span>Analysis ID: {recipeResult.analysis_id ?? 'Not available'}</span>
          </div>

          {recipeResult.summary && (
            <p className="sk-recipe-summary">{recipeResult.summary}</p>
          )}

          {recipeResult.disclaimer && (
            <small className="sk-disclaimer">{recipeResult.disclaimer}</small>
          )}
        </section>
      )}

    </main>
  )
}

export default SmartKitchen
