import { useEffect, useState } from 'react'
import {
  Thermometer,
  Plus,
  RefreshCw,
  Clock3,
  MapPin,
  ClipboardList,
  CheckCircle2,
  AlertTriangle,
  Info,
  Activity,
} from 'lucide-react'
import { motion } from 'framer-motion'
import {
  createTemperatureRecord,
  getTemperatureRecords,
} from '../services/api'
import './TemperatureMonitor.css'

const categories = [
  {
    value: 'refrigerated',
    label: 'Refrigerated Food',
  },
  {
    value: 'animal_origin_refrigerated',
    label: 'Refrigerated Animal-Origin Food',
  },
  {
    value: 'frozen',
    label: 'Frozen Food',
  },
  {
    value: 'hot_hold_vegetarian',
    label: 'Hot-Held Vegetarian Food',
  },
  {
    value: 'hot_hold_non_vegetarian',
    label: 'Hot-Held Non-Vegetarian Food',
  },
]

function formatCategory(category) {
  return categories.find((item) => item.value === category)?.label
    || (category || 'Unknown').replaceAll('_', ' ')
}

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return 'Date unavailable'

  return date.toLocaleString()
}

function getRecordsFromResponse(response) {
  if (Array.isArray(response)) return response
  if (Array.isArray(response?.records)) return response.records
  if (Array.isArray(response?.data)) return response.data
  return []
}

export default function TemperatureMonitor() {
  const [form, setForm] = useState({
    food_name: '',
    category: 'refrigerated',
    temperature_c: '',
    location: 'Kitchen',
    notes: '',
  })

  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function loadRecords() {
    setLoading(true)
    setError('')

    try {
      const response = await getTemperatureRecords(20)
      setRecords(getRecordsFromResponse(response))
    } catch (err) {
      setError(err?.message || 'Unable to load temperature records.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRecords()
  }, [])

  function updateField(event) {
    const { name, value } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()

    if (saving) return

    setError('')
    setSuccess('')

    const temperature = Number(form.temperature_c)

    if (!form.food_name.trim()) {
      setError('Please enter the food name.')
      return
    }

    if (form.temperature_c === '' || !Number.isFinite(temperature)) {
      setError('Please enter a valid temperature.')
      return
    }

    setSaving(true)

    try {
      await createTemperatureRecord({
        food_name: form.food_name.trim(),
        category: form.category,
        temperature_c: temperature,
        location: form.location.trim() || undefined,
        notes: form.notes.trim() || undefined,
      })

      setSuccess('Temperature reading saved successfully.')

      setForm((previous) => ({
        ...previous,
        food_name: '',
        temperature_c: '',
        notes: '',
      }))

      await loadRecords()
    } catch (err) {
      setError(err?.message || 'Unable to save the temperature reading.')
    } finally {
      setSaving(false)
    }
  }

  const safeCount = records.filter(
    (record) => record.status?.toLowerCase() === 'safe'
  ).length

  const alertCount = records.filter(
    (record) => record.status?.toLowerCase() === 'alert'
  ).length

  return (
    <div className="temperature-workspace">
      <motion.div
        className="temperature-header"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div>
          <div className="temperature-eyebrow">
            <Activity size={15} />
            FOOD SAFETY MANAGEMENT
          </div>

          <h1>Temperature Monitoring</h1>

          <p>
            Record food storage and holding temperatures, monitor safety
            status, and review your recent temperature history.
          </p>
        </div>

        <div className="temperature-header-icon">
          <Thermometer size={32} />
        </div>
      </motion.div>

      <div className="temperature-notice">
        <Info size={18} />
        <span>
          Enter readings from a suitable food thermometer. The backend
          evaluates each reading against the configured category threshold.
        </span>
      </div>

      <section className="temperature-stats">
        <div className="temperature-stat-card">
          <div className="temperature-stat-icon">
            <ClipboardList size={20} />
          </div>
          <span>Total Records</span>
          <strong>{records.length}</strong>
          <small>Recent readings</small>
        </div>

        <div className="temperature-stat-card">
          <div className="temperature-stat-icon temperature-safe-icon">
            <CheckCircle2 size={20} />
          </div>
          <span>Safe Readings</span>
          <strong>{safeCount}</strong>
          <small>Within configured limits</small>
        </div>

        <div className="temperature-stat-card">
          <div className="temperature-stat-icon temperature-alert-icon">
            <AlertTriangle size={20} />
          </div>
          <span>Alerts</span>
          <strong>{alertCount}</strong>
          <small>Require attention</small>
        </div>
      </section>

      <div className="temperature-content-grid">
        <section className="temperature-panel">
          <div className="temperature-panel-heading">
            <div className="temperature-panel-icon">
              <Plus size={20} />
            </div>

            <div>
              <h2>Record Temperature</h2>
              <p>Enter a new food temperature reading.</p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="temperature-form">
            <div className="temperature-field">
              <label htmlFor="temperature-food-name">Food Name</label>
              <input
                id="temperature-food-name"
                name="food_name"
                type="text"
                placeholder="e.g. Milk, Cooked Rice, Chicken"
                value={form.food_name}
                onChange={updateField}
                maxLength={150}
                required
              />
            </div>

            <div className="temperature-field">
              <label htmlFor="temperature-category">Food Category</label>
              <select
                id="temperature-category"
                name="category"
                value={form.category}
                onChange={updateField}
                required
              >
                {categories.map((category) => (
                  <option key={category.value} value={category.value}>
                    {category.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="temperature-field">
              <label htmlFor="temperature-reading">
                Temperature (°C)
              </label>

              <div className="temperature-input-wrapper">
                <Thermometer size={18} />
                <input
                  id="temperature-reading"
                  name="temperature_c"
                  type="number"
                  step="0.1"
                  placeholder="Enter temperature"
                  value={form.temperature_c}
                  onChange={updateField}
                  required
                />
                <span>°C</span>
              </div>
            </div>

            <div className="temperature-field">
              <label htmlFor="temperature-location">Storage Location</label>
              <input
                id="temperature-location"
                name="location"
                type="text"
                placeholder="e.g. Main Refrigerator"
                value={form.location}
                onChange={updateField}
                maxLength={150}
              />
            </div>

            <div className="temperature-field">
              <label htmlFor="temperature-notes">Notes (Optional)</label>
              <textarea
                id="temperature-notes"
                name="notes"
                placeholder="Add any additional observations..."
                value={form.notes}
                onChange={updateField}
                rows={3}
              />
            </div>

            {error && (
              <div className="temperature-message temperature-error">
                <AlertTriangle size={17} />
                <span>{error}</span>
              </div>
            )}

            {success && (
              <div className="temperature-message temperature-success">
                <CheckCircle2 size={17} />
                <span>{success}</span>
              </div>
            )}

            <button
              className="temperature-submit"
              type="submit"
              disabled={saving}
            >
              {saving ? (
                <>
                  <RefreshCw size={17} className="temperature-spin" />
                  Saving Reading...
                </>
              ) : (
                <>
                  <Plus size={17} />
                  Save Temperature Reading
                </>
              )}
            </button>
          </form>
        </section>

        <section className="temperature-panel temperature-history-panel">
          <div className="temperature-panel-heading">
            <div className="temperature-panel-icon">
              <Clock3 size={20} />
            </div>

            <div>
              <h2>Recent Readings</h2>
              <p>Your latest temperature monitoring records.</p>
            </div>

            <button
              type="button"
              className="temperature-refresh"
              onClick={loadRecords}
              disabled={loading}
              aria-label="Refresh temperature records"
              title="Refresh records"
            >
              <RefreshCw
                size={17}
                className={loading ? 'temperature-spin' : ''}
              />
            </button>
          </div>

          {loading ? (
            <div className="temperature-empty-state">
              <RefreshCw size={25} className="temperature-spin" />
              <p>Loading temperature records...</p>
            </div>
          ) : records.length === 0 ? (
            <div className="temperature-empty-state">
              <Thermometer size={32} />
              <h3>No readings yet</h3>
              <p>
                Your saved temperature readings will appear here.
              </p>
            </div>
          ) : (
            <div className="temperature-record-list">
              {records.map((record) => {
                const isSafe = record.status?.toLowerCase() === 'safe'

                return (
                  <article
                    className="temperature-record"
                    key={record.id}
                  >
                    <div className={`temperature-record-indicator ${
                      isSafe ? 'is-safe' : 'is-alert'
                    }`}>
                      {isSafe
                        ? <CheckCircle2 size={19} />
                        : <AlertTriangle size={19} />}
                    </div>

                    <div className="temperature-record-main">
                      <div className="temperature-record-top">
                        <strong>{record.food_name}</strong>

                        <span className={`temperature-status ${
                          isSafe ? 'status-safe' : 'status-alert'
                        }`}>
                          {record.status || 'Unknown'}
                        </span>
                      </div>

                      <div className="temperature-record-reading">
                        <Thermometer size={15} />
                        <strong>
                          {record.temperature_c}°C
                        </strong>
                        <span>{formatCategory(record.category)}</span>
                      </div>

                      {record.threshold_description && (
                        <p className="temperature-threshold">
                          {record.threshold_description}
                        </p>
                      )}

                      {record.location && (
                        <div className="temperature-record-meta">
                          <MapPin size={13} />
                          <span>{record.location}</span>
                        </div>
                      )}

                      {record.notes && (
                        <p className="temperature-record-notes">
                          {record.notes}
                        </p>
                      )}

                      <div className="temperature-record-date">
                        <Clock3 size={13} />
                        <span>{formatDate(record.recorded_at)}</span>
                      </div>
                    </div>
                  </article>
                )
              })}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}