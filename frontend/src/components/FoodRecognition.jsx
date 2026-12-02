
import { useEffect, useRef, useState } from 'react'
import {
  Upload,
  Image as ImageIcon,
  Sparkles,
  LoaderCircle,
  X,
  CheckCircle2,
  AlertTriangle,
  Utensils,
  Leaf,
  RotateCcw,
  FileImage,
} from 'lucide-react'
import { analyzeFoodImage } from '../services/api'

const MAX_FILE_SIZE = 10 * 1024 * 1024

function formatConfidence(value) {
  if (typeof value === 'number') {
    return `${Math.round(value * 100)}%`
  }

  return value || 'Not provided'
}

function getConfidenceWidth(value) {
  if (typeof value !== 'number') return 0
  return Math.max(0, Math.min(100, value * 100))
}

export default function FoodRecognition() {
  const fileInputRef = useRef(null)

  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [notes, setNotes] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    if (!file) {
      setPreview('')
      return
    }

    const objectUrl = URL.createObjectURL(file)
    setPreview(objectUrl)

    return () => URL.revokeObjectURL(objectUrl)
  }, [file])

  function validateFile(selectedFile) {
    if (!selectedFile) return false

    if (!selectedFile.type.startsWith('image/')) {
      setError('Please select a valid image file.')
      return false
    }

    if (selectedFile.size > MAX_FILE_SIZE) {
      setError('The image must be smaller than 10 MB.')
      return false
    }

    setError('')
    setResult(null)
    setFile(selectedFile)
    return true
  }

  function handleFileChange(event) {
    const selectedFile = event.target.files?.[0]
    if (selectedFile) validateFile(selectedFile)
    event.target.value = ''
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)

    const droppedFile = event.dataTransfer.files?.[0]
    if (droppedFile) validateFile(droppedFile)
  }

  async function handleAnalyze() {
    if (!file || loading) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const data = await analyzeFoodImage(file, notes.trim())
      setResult(data)
    } catch (err) {
      setError(
        err?.message ||
          'Food analysis failed. Check that the backend is running and try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  function resetWorkspace() {
    setFile(null)
    setResult(null)
    setNotes('')
    setError('')
    setLoading(false)

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  return (
    <div className="fr-page">
      <div className="fr-heading">
        <div>
          <div className="fr-eyebrow">
            <Sparkles size={15} />
            AI-POWERED FOOD INTELLIGENCE
          </div>
          <h1>Food Recognition</h1>
          <p>
            Upload a food image to identify dishes, ingredients, and visible
            dietary observations.
          </p>
        </div>

        <button
          className="fr-reset-button"
          onClick={resetWorkspace}
          disabled={loading}
        >
          <RotateCcw size={16} />
          Reset workspace
        </button>
      </div>

      <div className="fr-workspace">
        <section className="fr-panel fr-upload-panel">
          <div className="fr-panel-heading">
            <div>
              <span className="fr-step">STEP 01</span>
              <h2>Upload your food image</h2>
              <p>Choose a clear image for the best recognition results.</p>
            </div>
            <div className="fr-heading-icon">
              <ImageIcon size={21} />
            </div>
          </div>

          {!preview ? (
            <div
              className={`fr-dropzone ${dragging ? 'is-dragging' : ''}`}
              onDragOver={(event) => {
                event.preventDefault()
                setDragging(true)
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault()
                  fileInputRef.current?.click()
                }
              }}
              role="button"
              tabIndex={0}
            >
              <div className="fr-upload-icon">
                <Upload size={25} />
              </div>
              <h3>Drag and drop your image here</h3>
              <p>or click to browse your device</p>
              <span className="fr-file-types">
                JPG, JPEG, PNG, WEBP · Maximum 10 MB
              </span>
            </div>
          ) : (
            <div className="fr-preview-container">
              <img
                src={preview}
                alt="Selected food for recognition"
                className="fr-image-preview"
              />
              <div className="fr-file-info">
                <div className="fr-file-name">
                  <FileImage size={17} />
                  <span>{file?.name}</span>
                </div>
                <button
                  className="fr-remove-image"
                  onClick={() => {
                    setFile(null)
                    setResult(null)
                    setError('')
                  }}
                  disabled={loading}
                  aria-label="Remove selected image"
                >
                  <X size={17} />
                </button>
              </div>
            </div>
          )}

          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            hidden
            onChange={handleFileChange}
          />

          <div className="fr-notes">
            <label htmlFor="fr-notes">Additional notes (optional)</label>
            <textarea
              id="fr-notes"
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              placeholder="For example: This is a homemade lunch. Identify the visible ingredients..."
              rows={3}
              maxLength={1000}
            />
            <span>{notes.length}/1000 characters</span>
          </div>

          {error && (
            <div className="fr-error" role="alert">
              <AlertTriangle size={18} />
              <span>{error}</span>
            </div>
          )}

          <button
            className="fr-analyze-button"
            onClick={handleAnalyze}
            disabled={!file || loading}
          >
            {loading ? (
              <>
                <LoaderCircle className="fr-spin" size={19} />
                Analyzing image...
              </>
            ) : (
              <>
                <Sparkles size={18} />
                Analyze food image
              </>
            )}
          </button>

          <p className="fr-privacy-note">
            <CheckCircle2 size={14} />
            Analysis is processed by your configured FoodVerse backend.
          </p>
        </section>

        <section className="fr-panel fr-results-panel">
          <div className="fr-panel-heading">
            <div>
              <span className="fr-step">STEP 02</span>
              <h2>Recognition results</h2>
              <p>Your AI-generated food analysis will appear here.</p>
            </div>
            <div className="fr-heading-icon">
              <Sparkles size={21} />
            </div>
          </div>

          {!result && !loading && (
            <div className="fr-empty-state">
              <div className="fr-empty-icon">
                <Utensils size={31} />
              </div>
              <h3>Waiting for your image</h3>
              <p>
                Upload a food image and select Analyze to see the detected
                dish, ingredients, and observations.
              </p>
              <div className="fr-empty-tags">
                <span>Dish identification</span>
                <span>Ingredient detection</span>
                <span>Dietary observations</span>
              </div>
            </div>
          )}

          {loading && (
            <div className="fr-loading-state">
              <div className="fr-loading-orbit">
                <LoaderCircle className="fr-spin" size={35} />
              </div>
              <h3>Analyzing your food image</h3>
              <p>
                The AI model is examining the image and identifying visible
                food items. This may take a little time.
              </p>
            </div>
          )}

          {result && (
            <div className="fr-result-content">
              <div className="fr-result-status">
                <CheckCircle2 size={17} />
                Analysis completed
                {result.analysis_id && (
                  <span>ID: {result.analysis_id}</span>
                )}
              </div>

              {result.is_food_image === false ? (
                <div className="fr-non-food">
                  <AlertTriangle size={23} />
                  <div>
                    <h3>No food image detected</h3>
                    <p>
                      The model did not identify this upload as a food image.
                      Try another image with food clearly visible.
                    </p>
                  </div>
                </div>
              ) : (
                <>
                  <div className="fr-dish-card">
                    <span className="fr-result-label">IDENTIFIED DISH</span>
                    <h3>{result.dish_name || 'Dish not identified'}</h3>
                    {result.cuisine_or_style && (
                      <span className="fr-cuisine">
                        {result.cuisine_or_style}
                      </span>
                    )}
                    {result.summary && <p>{result.summary}</p>}
                  </div>

                  <div className="fr-section">
                    <div className="fr-section-title">
                      <h3>Detected food items</h3>
                      <span>
                        {result.detected_items?.length || 0} items
                      </span>
                    </div>

                    {result.detected_items?.length ? (
                      <div className="fr-food-list">
                        {result.detected_items.map((item, index) => (
                          <div
                            className="fr-food-item"
                            key={`${item.name}-${index}`}
                          >
                            <div className="fr-food-item-top">
                              <div>
                                <h4>{item.name}</h4>
                                <span>
                                  {item.category || 'Food item'}
                                  {item.estimated_portion
                                    ? ` · ${item.estimated_portion}`
                                    : ''}
                                </span>
                              </div>
                              <div className="fr-confidence">
                                <strong>
                                  {formatConfidence(item.confidence)}
                                </strong>
                                <span>
                                  {item.confidence_label || 'Confidence'}
                                </span>
                              </div>
                            </div>

                            {typeof item.confidence === 'number' && (
                              <div className="fr-confidence-track">
                                <div
                                  className="fr-confidence-fill"
                                  style={{
                                    width: `${getConfidenceWidth(item.confidence)}%`,
                                  }}
                                />
                              </div>
                            )}

                            {item.visual_cues?.length > 0 && (
                              <p className="fr-visual-cues">
                                Visual cues: {item.visual_cues.join(', ')}
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="fr-muted">
                        No individual food items were returned.
                      </p>
                    )}
                  </div>

                  {result.dietary_observations?.length > 0 && (
                    <div className="fr-section">
                      <div className="fr-section-title">
                        <h3>
                          <Leaf size={17} />
                          Dietary observations
                        </h3>
                      </div>
                      <ul className="fr-observation-list">
                        {result.dietary_observations.map((observation, i) => (
                          <li key={i}>{observation}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}

              {result.warnings?.length > 0 && (
                <div className="fr-warning-box">
                  <AlertTriangle size={18} />
                  <div>
                    <strong>Warnings</strong>
                    <ul>
                      {result.warnings.map((warning, index) => (
                        <li key={index}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              <div className="fr-result-footer">
                {result.model_used && (
                  <span>Model: {result.model_used}</span>
                )}
                {result.disclaimer && <p>{result.disclaimer}</p>}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
