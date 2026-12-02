
import { useState } from 'react'
import {
  Salad,
  Plus,
  Trash2,
  Sparkles,
  LoaderCircle,
  Flame,
  Beef,
  Wheat,
  Droplets,
  HeartPulse,
  AlertTriangle,
  CheckCircle2,
  RotateCcw,
  Utensils,
} from 'lucide-react'

import { estimateNutrition } from '../services/api'

// Nutrient definitions
const nutrientDefinitions = [
  { key: 'calories_kcal', label: 'Calories', unit: 'kcal', icon: Flame },
  { key: 'protein_g', label: 'Protein', unit: 'g', icon: Beef },
  { key: 'carbohydrates_g', label: 'Carbohydrates', unit: 'g', icon: Wheat },
  { key: 'fat_g', label: 'Total fat', unit: 'g', icon: Droplets },
  { key: 'fiber_g', label: 'Fiber', unit: 'g', icon: Salad },
  { key: 'sugar_g', label: 'Sugar', unit: 'g', icon: Sparkles },
  { key: 'sodium_mg', label: 'Sodium', unit: 'mg', icon: Droplets },
  { key: 'saturated_fat_g', label: 'Saturated fat', unit: 'g', icon: HeartPulse },
]

// Create a new food item
const createItem = () => ({
  id: `${Date.now()}-${Math.random()}`,
  name: '',
  quantity: '1',
  portion_grams: '',
  portion_description: '',
})

// Format nutrient values
function formatValue(value, unit = '') {
  if (value === null || value === undefined || value === '') {
    return '—'
  }

  const numericValue = Number(value)

  if (!Number.isFinite(numericValue)) {
    return `${value}${unit ? ` ${unit}` : ''}`
  }

  return `${Number(numericValue.toFixed(2))}${unit ? ` ${unit}` : ''}`
}

// Convert database labels into readable text
function formatLabel(value) {
  return String(value ?? '')
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

// Nutrient card
function NutrientCard({ definition, value }) {
  const Icon = definition.icon

  return (
    <div className="na-nutrient-card">
      <div className="na-nutrient-icon">
        <Icon size={18} />
      </div>

      <span>{definition.label}</span>

      <strong>
        {formatValue(value, definition.unit)}
      </strong>
    </div>
  )
}

// Health score component
function HealthScore({ healthScore }) {
  if (!healthScore) return null

  const score = Number(healthScore.score)

  const validScore = Number.isFinite(score)

  const displayScore = validScore
    ? Math.max(0, Math.min(100, score))
    : null

  const criteria = healthScore.criteria_breakdown

  return (
    <section className="na-health-card">

      <div className="na-health-heading">
        <div>
          <span className="na-section-eyebrow">
            NUTRITION QUALITY
          </span>

          <h3>Health score</h3>
        </div>

        <div className="na-health-icon">
          <HeartPulse size={21} />
        </div>
      </div>

      <div className="na-score-row">

        <div className="na-score-circle">
          <strong>
            {displayScore === null ? '—' : displayScore}
          </strong>

          <span>
            {displayScore === null ? 'Score' : 'out of 100'}
          </span>
        </div>

        <div className="na-score-copy">
          <h4>
            {healthScore.rating_label || 'Nutrition rating'}
          </h4>

          <p>
            {healthScore.explanation ||
              'No score explanation was provided.'}
          </p>
        </div>

      </div>

      {/* Actual health score criteria */}
      {criteria && (
        <div className="na-criteria">

          <h4>Score breakdown</h4>

          {Array.isArray(criteria) ? (

            criteria.length > 0 ? (

              <div className="na-criteria-list">

                {criteria.map((criterion, index) => {

                  if (typeof criterion === 'string') {
                    return (
                      <div className="na-criterion" key={index}>
                        <span>{criterion}</span>
                      </div>
                    )
                  }

                  const points = Number(criterion.points_delta)

                  return (
                    <div
                      className="na-criterion"
                      key={`${criterion.criterion || 'criterion'}-${index}`}
                    >

                      <div className="na-criteria-header">

                        <strong>
                          {criterion.criterion ||
                            criterion.name ||
                            criterion.label ||
                            `Criterion ${index + 1}`}
                        </strong>

                        {Number.isFinite(points) && (
                          <span>
                            {points > 0 ? '+' : ''}
                            {points} points
                          </span>
                        )}

                      </div>

                      {criterion.observed_value !== undefined && (
                        <p>
                          <strong>Observed:</strong>{' '}
                          {criterion.observed_value}
                        </p>
                      )}

                      {criterion.target_range && (
                        <p>
                          <strong>Target:</strong>{' '}
                          {criterion.target_range}
                        </p>
                      )}

                      {criterion.rationale && (
                        <small>{criterion.rationale}</small>
                      )}

                    </div>
                  )
                })}

              </div>

            ) : (
              <p>No score breakdown is available.</p>
            )

          ) : typeof criteria === 'object' ? (

            <div className="na-criteria-list">

              {Object.entries(criteria).map(([key, value]) => (
                <div className="na-criterion" key={key}>

                  <div className="na-criteria-header">
                    <strong>{formatLabel(key)}</strong>
                  </div>

                  <p>
                    {typeof value === 'object'
                      ? value?.rationale ||
                        value?.value ||
                        value?.score ||
                        '—'
                      : String(value)}
                  </p>

                </div>
              ))}

            </div>

          ) : (
            <p>{String(criteria)}</p>
          )}

        </div>
      )}

      {/* Recommendations */}
      {healthScore.recommendations?.length > 0 && (
        <div className="na-recommendations">

          <h4>Recommendations</h4>

          <ul>
            {healthScore.recommendations.map(
              (recommendation, index) => (
                <li key={index}>{recommendation}</li>
              )
            )}
          </ul>

        </div>
      )}

    </section>
  )
}

// Main Nutrition Analyzer
export default function NutritionAnalyzer() {

  const [mealTitle, setMealTitle] = useState('')

  const [items, setItems] = useState([createItem()])

  const [result, setResult] = useState(null)

  const [loading, setLoading] = useState(false)

  const [error, setError] = useState('')

  // Update food item
  function updateItem(id, field, value) {
    setItems((current) =>
      current.map((item) =>
        item.id === id
          ? { ...item, [field]: value }
          : item
      )
    )
  }

  // Add food item
  function addItem() {
    if (items.length >= 30) return

    setItems((current) => [...current, createItem()])

    setError('')
  }

  // Remove food item
  function removeItem(id) {
    setItems((current) => {
      if (current.length === 1) {
        return [createItem()]
      }

      return current.filter((item) => item.id !== id)
    })

    setResult(null)
  }

  // Reset workspace
  function resetWorkspace() {
    setMealTitle('')

    setItems([createItem()])

    setResult(null)

    setError('')

    setLoading(false)
  }

  // Submit nutrition analysis
  async function handleAnalyze(event) {
    event.preventDefault()

    if (loading) return

    const validItems = items.filter((item) =>
      item.name.trim()
    )

    if (validItems.length === 0) {
      setError('Please enter at least one food item.')
      return
    }

    const invalidQuantity = validItems.some(
      (item) =>
        !Number.isFinite(Number(item.quantity)) ||
        Number(item.quantity) <= 0
    )

    if (invalidQuantity) {
      setError(
        'Each food item must have a quantity greater than zero.'
      )
      return
    }

    const invalidPortion = validItems.some(
      (item) =>
        item.portion_grams.trim() &&
        (
          !Number.isFinite(Number(item.portion_grams)) ||
          Number(item.portion_grams) <= 0
        )
    )

    if (invalidPortion) {
      setError(
        'Portion size in grams must be a number greater than zero.'
      )
      return
    }

    const payload = {
      items: validItems.map((item) => ({
        name: item.name.trim(),

        quantity: Number(item.quantity),

        portion_grams: item.portion_grams.trim()
          ? Number(item.portion_grams)
          : null,

        portion_description:
          item.portion_description.trim() || null,
      })),

      ...(mealTitle.trim()
        ? { meal_title: mealTitle.trim() }
        : {}),
    }

    setLoading(true)

    setError('')

    setResult(null)

    try {
      const data = await estimateNutrition(payload)

      setResult(data)

    } catch (err) {

      setError(
        err?.message ||
          'Nutrition analysis failed. Check your backend connection and try again.'
      )

    } finally {

      setLoading(false)

    }
  }

  // Total nutrition values
  const totalNutrients = result?.total_nutrients

  const hasNutrients =
    totalNutrients &&
    Object.values(totalNutrients).some(
      (value) =>
        value !== null &&
        value !== undefined &&
        Number.isFinite(Number(value))
    )

  // Backend may return missing items as a number or an array.
  const missingItems = Array.isArray(result?.items_missing_data)
    ? result.items_missing_data
    : []

  const missingCount =
    typeof result?.items_missing_data === 'number'
      ? result.items_missing_data
      : missingItems.length

  return (

    <div className="na-page">

      {/* Page heading */}
      <div className="na-heading">

        <div>

          <div className="na-eyebrow">
            <Sparkles size={15} />
            AI-POWERED NUTRITION INTELLIGENCE
          </div>

          <h1>Nutrition Analyzer</h1>

          <p>
            Explore the nutritional composition of your meal with
            AI-assisted food data and portion estimates.
          </p>

        </div>

        <button
          className="na-reset-button"
          onClick={resetWorkspace}
          disabled={loading}
        >
          <RotateCcw size={16} />
          Reset
        </button>

      </div>

      <div className="na-layout">

        {/* LEFT PANEL: FOOD INPUT */}
        <section className="na-panel na-input-panel">

          <div className="na-panel-heading">

            <div>
              <span className="na-step">STEP 01</span>

              <h2>Build your meal</h2>

              <p>
                Add the foods and portions you want to analyze.
              </p>
            </div>

            <div className="na-heading-icon">
              <Salad size={21} />
            </div>

          </div>

          <form onSubmit={handleAnalyze}>

            <div className="na-field">

              <label htmlFor="na-meal-title">
                Meal name (optional)
              </label>

              <input
                id="na-meal-title"
                type="text"
                value={mealTitle}
                onChange={(event) =>
                  setMealTitle(event.target.value)
                }
                placeholder="e.g. Breakfast, Lunch, Tomato salad"
                maxLength={120}
              />

            </div>

            <div className="na-items-heading">

              <div>
                <h3>Food items</h3>

                <span>{items.length} of 30 items</span>
              </div>

              <button
                type="button"
                className="na-add-button"
                onClick={addItem}
                disabled={items.length >= 30 || loading}
              >
                <Plus size={16} />
                Add food
              </button>

            </div>

            <div className="na-items-list">

              {items.map((item, index) => (

                <div className="na-item-card" key={item.id}>

                  <div className="na-item-card-heading">

                    <span>
                      FOOD ITEM {String(index + 1).padStart(2, '0')}
                    </span>

                    <button
                      type="button"
                      className="na-delete-button"
                      onClick={() => removeItem(item.id)}
                      disabled={loading}
                      aria-label={`Remove food item ${index + 1}`}
                    >
                      <Trash2 size={15} />
                    </button>

                  </div>

                  <div className="na-field">

                    <label htmlFor={`na-name-${item.id}`}>
                      Food name
                    </label>

                    <input
                      id={`na-name-${item.id}`}
                      type="text"
                      value={item.name}
                      onChange={(event) =>
                        updateItem(item.id, 'name', event.target.value)
                      }
                      placeholder="e.g. Tomato, Rice, Paneer"
                      maxLength={120}
                    />

                  </div>

                  <div className="na-form-grid">

                    <div className="na-field">

                      <label htmlFor={`na-quantity-${item.id}`}>
                        Quantity
                      </label>

                      <input
                        id={`na-quantity-${item.id}`}
                        type="number"
                        min="0.01"
                        step="any"
                        value={item.quantity}
                        onChange={(event) =>
                          updateItem(item.id, 'quantity', event.target.value)
                        }
                      />

                    </div>

                    <div className="na-field">

                      <label htmlFor={`na-grams-${item.id}`}>
                        Portion (grams)
                      </label>

                      <input
                        id={`na-grams-${item.id}`}
                        type="number"
                        min="0.01"
                        step="any"
                        value={item.portion_grams}
                        onChange={(event) =>
                          updateItem(
                            item.id,
                            'portion_grams',
                            event.target.value
                          )
                        }
                        placeholder="Optional"
                      />

                    </div>

                  </div>

                  <div className="na-field">

                    <label htmlFor={`na-description-${item.id}`}>
                      Portion description (optional)
                    </label>

                    <input
                      id={`na-description-${item.id}`}
                      type="text"
                      value={item.portion_description}
                      onChange={(event) =>
                        updateItem(
                          item.id,
                          'portion_description',
                          event.target.value
                        )
                      }
                      placeholder="e.g. 1 medium tomato, 1 cup cooked rice"
                      maxLength={160}
                    />

                  </div>

                </div>

              ))}

            </div>

            <div className="na-input-hint">

              <Utensils size={16} />

              <p>
                Providing a portion in grams or a clear serving
                description can help improve the estimate.
              </p>

            </div>

            {error && (

              <div className="na-error" role="alert">

                <AlertTriangle size={17} />

                <span>{error}</span>

              </div>

            )}

            <button
              type="submit"
              className="na-analyze-button"
              disabled={loading}
            >

              {loading ? (

                <>
                  <LoaderCircle className="na-spin" size={19} />
                  Analyzing nutrition...
                </>

              ) : (

                <>
                  <Sparkles size={18} />
                  Analyze nutrition
                </>

              )}

            </button>

            <p className="na-privacy-note">

              <CheckCircle2 size={14} />

              Powered by your FoodVerse nutrition backend.

            </p>

          </form>

        </section>

        {/* RIGHT PANEL: RESULTS */}
        <section className="na-panel na-results-panel">

          <div className="na-panel-heading">

            <div>
              <span className="na-step">STEP 02</span>

              <h2>Nutrition results</h2>

              <p>
                Your meal's estimated nutritional profile.
              </p>
            </div>

            <div className="na-heading-icon">
              <HeartPulse size={21} />
            </div>

          </div>

          {/* Empty state */}
          {!result && !loading && (

            <div className="na-empty-state">

              <div className="na-empty-icon">
                <Salad size={32} />
              </div>

              <h3>Your nutrition report starts here</h3>

              <p>
                Add one or more food items, specify their portions,
                and run the analysis to view the nutritional breakdown.
              </p>

              <div className="na-empty-tags">
                <span>Calories</span>
                <span>Macronutrients</span>
                <span>Health score</span>
              </div>

            </div>

          )}

          {/* Loading state */}
          {loading && (

            <div className="na-loading-state">

              <LoaderCircle className="na-spin" size={38} />

              <h3>Calculating nutrition</h3>

              <p>
                Your backend is estimating food nutrients and
                preparing your meal report.
              </p>

            </div>

          )}

          {/* Analysis results */}
          {result && (

            <div className="na-result-content">

              {/* Analysis status */}
              <div className="na-result-status">

                <CheckCircle2 size={17} />

                Analysis completed

                {result.analysis_id && (
                  <span>ID: {result.analysis_id}</span>
                )}

              </div>

              {/* Meal title */}
              <div className="na-meal-summary">

                <div>
                  <span className="na-section-eyebrow">
                    MEAL ANALYSIS
                  </span>

                  <h3>
                    {result.meal_title || mealTitle || 'Your meal'}
                  </h3>
                </div>

                <div className="na-estimate-badge">
                  {result.is_estimate
                    ? 'Estimated values'
                    : 'Nutrition data'}
                </div>

              </div>

              {/* Total nutrients */}
              {hasNutrients ? (

                <div className="na-nutrient-grid">

                  {nutrientDefinitions.map((definition) => (

                    <NutrientCard
                      key={definition.key}
                      definition={definition}
                      value={totalNutrients[definition.key]}
                    />

                  ))}

                </div>

              ) : (

                <div className="na-no-data">

                  Total nutrient values were not returned for this meal.

                </div>

              )}

              {/* Portion warning */}
              {result.needs_portion_confirmation && (

                <div className="na-portion-alert">

                  <AlertTriangle size={18} />

                  <div>
                    <strong>Portion confirmation needed</strong>

                    <p>
                      Review the portions of your food items for a
                      more complete estimate.
                    </p>
                  </div>

                </div>

              )}

              {/* Incomplete data warning */}
              {result.is_complete === false && (

                <div className="na-portion-alert">

                  <AlertTriangle size={18} />

                  <div>
                    <strong>Incomplete nutrition data</strong>

                    <p>
                      Some food items do not have complete nutrition data.
                    </p>
                  </div>

                </div>

              )}

              {/* Health score */}
              <HealthScore healthScore={result.health_score} />

              {/* Food item breakdown */}
              {result.items?.length > 0 && (

                <section className="na-section">

                  <div className="na-section-heading">

                    <h3>Item breakdown</h3>

                    <span>
                      {result.items.length} items
                    </span>

                  </div>

                  <div className="na-item-results">

                    {result.items.map((item, index) => (

                      <div
                        className="na-item-result"
                        key={item.source_id || `${item.requested_name || 'food'}-${index}`}
                      >

                        <div className="na-item-result-heading">

                          <div>

                            <h4>
                              {item.requested_name ||
                                item.name ||
                                `Food item ${index + 1}`}
                            </h4>

                            {/* Matched database food */}
                            {item.matched_food_name && (

                              <span>
                                Database match: {item.matched_food_name}
                              </span>

                            )}

                            {/* Data source */}
                            {item.data_source && (

                              <span>
                                Source: {formatLabel(item.data_source)}
                              </span>

                            )}

                            {/* Source status */}
                            {item.source_status && (

                              <span>
                                Status: {formatLabel(item.source_status)}
                              </span>

                            )}

                            {/* Portion information */}
                            {item.effective_portion_grams !== null &&
                              item.effective_portion_grams !== undefined && (

                                <span>
                                  Portion: {formatValue(
                                    item.effective_portion_grams,
                                    'g'
                                  )}
                                </span>

                              )}

                            {item.portion_source && (

                              <span>
                                Portion source: {formatLabel(item.portion_source)}
                              </span>

                            )}

                            {item.portion_note && (

                              <span>
                                {item.portion_note}
                              </span>

                            )}

                          </div>

                          {item.matched_food_name && (

                            <span className="na-match-badge">
                              Matched
                            </span>

                          )}

                        </div>

                        {/* Individual nutrients */}
                        {item.nutrients && (

                          <div className="na-item-nutrients">

                            {nutrientDefinitions
                              .filter((definition) => {

                                const value = item.nutrients[definition.key]

                                return (
                                  value !== null &&
                                  value !== undefined
                                )

                              })
                              .map((definition) => (

                                <span key={definition.key}>

                                  {definition.label}:{' '}

                                  <strong>
                                    {formatValue(
                                      item.nutrients[definition.key],
                                      definition.unit
                                    )}
                                  </strong>

                                </span>

                              ))}

                          </div>

                        )}

                        {/* Database lookup notes */}
                        {item.lookup_notes?.length > 0 && (

                          <div className="na-item-notes">

                            {item.lookup_notes.map((note, noteIndex) => (
                              <p key={noteIndex}>{note}</p>
                            ))}

                          </div>

                        )}

                      </div>

                    ))}

                  </div>

                </section>

              )}

              {/* Missing nutrition data */}
              {missingCount > 0 && (

                <div className="na-missing-data">

                  <strong>
                    Items missing nutrition data
                  </strong>

                  {missingItems.length > 0 ? (

                    <p>
                      {missingItems
                        .map((item) =>
                          typeof item === 'string'
                            ? item
                            : item.name ||
                              item.requested_name ||
                              JSON.stringify(item)
                        )
                        .join(', ')}
                    </p>

                  ) : (

                    <p>
                      Nutrition data is unavailable for {missingCount}{' '}
                      food item(s).
                    </p>

                  )}

                </div>

              )}

              {/* Analysis summary */}
              {result.summary && (

                <div className="na-summary-box">

                  <h3>Analysis summary</h3>

                  <p>{result.summary}</p>

                </div>

              )}

              {/* Backend warnings */}
              {result.warnings?.length > 0 && (

                <div className="na-warning-box">

                  <AlertTriangle size={18} />

                  <div>

                    <strong>Important notes</strong>

                    <ul>
                      {result.warnings.map((warning, index) => (
                        <li key={index}>{warning}</li>
                      ))}
                    </ul>

                  </div>

                </div>

              )}

              {/* Disclaimer */}
              <div className="na-result-footer">

                {result.disclaimer && (
                  <p>{result.disclaimer}</p>
                )}

                <span>
                  Nutritional estimates may vary with ingredients,
                  preparation, and portion size.
                </span>

              </div>

            </div>

          )}

        </section>

      </div>

    </div>

  )
}
