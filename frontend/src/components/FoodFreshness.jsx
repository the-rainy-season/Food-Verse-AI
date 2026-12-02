
import { useEffect, useRef, useState } from 'react'
import {
  Upload,
  Image as ImageIcon,
  X,
  Sparkles,
  Leaf,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  Clock3,
  RefreshCw,
  Info,
  ScanLine,
  Eye,
  FlaskConical,
  FileImage,
} from 'lucide-react'
import { motion } from 'framer-motion'
import { analyzeFreshness } from '../services/api'

function formatStatus(status) {
  if (!status) return 'Status unavailable'

  return status
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

function getStatusDetails(status) {
  const value = (status || '').toLowerCase()

  if (value.includes('fresh')) {
    return {
      label: 'Appears Fresh',
      className: 'freshness-good',
      icon: CheckCircle2,
    }
  }

  if (
    value.includes('spoiled') ||
    value.includes('rotten') ||
    value.includes('unsafe')
  ) {
    return {
      label: formatStatus(status),
      className: 'freshness-danger',
      icon: AlertTriangle,
    }
  }

  if (
    value.includes('stale') ||
    value.includes('aging') ||
    value.includes('moderate')
  ) {
    return {
      label: formatStatus(status),
      className: 'freshness-warning',
      icon: AlertTriangle,
    }
  }

  return {
    label: formatStatus(status),
    className: 'freshness-neutral',
    icon: Info,
  }
}

function formatFileSize(bytes) {
  if (!bytes) return 'Unknown size'

  return bytes < 1024 * 1024
    ? `${(bytes / 1024).toFixed(1)} KB`
    : `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function FoodFreshness() {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [dragActive, setDragActive] = useState(false)

  const inputRef = useRef(null)

  useEffect(() => {
    if (!file) {
      setPreview('')
      return
    }

    const objectUrl = URL.createObjectURL(file)
    setPreview(objectUrl)

    return () => URL.revokeObjectURL(objectUrl)
  }, [file])

  function selectFile(selectedFile) {
    setError('')
    setResult(null)

    if (!selectedFile) return

    if (!selectedFile.type.startsWith('image/')) {
      setError('Please select a valid image file.')
      return
    }

    const maximumSize = 10 * 1024 * 1024

    if (selectedFile.size > maximumSize) {
      setError('Image size must be 10 MB or smaller.')
      return
    }

    setFile(selectedFile)
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragActive(false)

    const droppedFile = event.dataTransfer.files?.[0]
    selectFile(droppedFile)
  }

  async function handleAnalyze() {
    if (!file || loading) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = await analyzeFreshness(file)
      const analysis = response?.data ?? response

      if (!analysis || typeof analysis !== 'object') {
        throw new Error('The server returned an invalid analysis response.')
      }

      setResult(analysis)
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
        err?.message ||
        'Unable to analyze this image. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  function resetAnalysis() {
    setFile(null)
    setResult(null)
    setError('')

    if (inputRef.current) {
      inputRef.current.value = ''
    }
  }

  const statusDetails = result
    ? getStatusDetails(result.freshness_status)
    : null

  const StatusIcon = statusDetails?.icon

  const confidence = typeof result?.confidence === 'number'
    ? Math.round(
        result.confidence <= 1
          ? result.confidence * 100
          : result.confidence
      )
    : null

  return (
    <div className="freshness-workspace">
      <motion.div
        className="freshness-header"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div>
          <div className="freshness-eyebrow">
            <Sparkles size={14} />
            AI FOOD INTELLIGENCE
          </div>

          <h1>Food Freshness Detection</h1>

          <p>
            Analyze food images to identify visible freshness indicators
            and receive AI-generated handling recommendations.
          </p>
        </div>

        <div className="freshness-header-icon">
          <Leaf size={30} />
        </div>
      </motion.div>

      <div className="freshness-info-strip">
        <Info size={18} />
        <span>
          Visual assessment only. AI cannot detect invisible bacteria,
          toxins, or other food safety hazards.
        </span>
      </div>

      <div className="freshness-main-grid">
        <section className="freshness-panel">
          <div className="freshness-panel-heading">
            <div className="freshness-heading-icon">
              <ScanLine size={19} />
            </div>

            <div>
              <h2>Upload Food Image</h2>
              <p>Select an image for freshness analysis.</p>
            </div>
          </div>

          <div
            className={`freshness-upload-zone ${
              dragActive ? 'drag-active' : ''
            } ${preview ? 'has-preview' : ''}`}
            onDragOver={(event) => {
              event.preventDefault()
              setDragActive(true)
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => {
              if (!preview) inputRef.current?.click()
            }}
            role="button"
            tabIndex={0}
            onKeyDown={(event) => {
              if (
                !preview &&
                (event.key === 'Enter' || event.key === ' ')
              ) {
                event.preventDefault()
                inputRef.current?.click()
              }
            }}
          >
            {preview ? (
              <div className="freshness-preview-wrapper">
                <img
                  src={preview}
                  alt="Selected food"
                  className="freshness-preview-image"
                />

                <button
                  type="button"
                  className="freshness-remove-image"
                  onClick={(event) => {
                    event.stopPropagation()
                    resetAnalysis()
                  }}
                  aria-label="Remove image"
                >
                  <X size={17} />
                </button>

                <div className="freshness-image-overlay">
                  <FileImage size={15} />
                  <span>{file?.name}</span>
                </div>
              </div>
            ) : (
              <div className="freshness-upload-content">
                <div className="freshness-upload-icon">
                  <Upload size={27} />
                </div>

                <h3>Drop your food image here</h3>

                <p>
                  or click to browse files from your device
                </p>

                <span className="freshness-file-hint">
                  JPG, JPEG, PNG, WEBP · Maximum 10 MB
                </span>
              </div>
            )}
          </div>

          <input
            ref={inputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp,image/*"
            hidden
            onChange={(event) => {
              selectFile(event.target.files?.[0])
              event.target.value = ''
            }}
          />

          {file && (
            <div className="freshness-file-details">
              <div className="freshness-file-icon">
                <ImageIcon size={18} />
              </div>

              <div className="freshness-file-text">
                <strong>{file.name}</strong>
                <span>{formatFileSize(file.size)}</span>
              </div>

              <CheckCircle2 size={18} className="freshness-file-check" />
            </div>
          )}

          {error && (
            <div className="freshness-error">
              <AlertTriangle size={17} />
              <span>{error}</span>
            </div>
          )}

          <div className="freshness-upload-actions">
            <button
              type="button"
              className="freshness-analyze-button"
              onClick={handleAnalyze}
              disabled={!file || loading}
            >
              {loading ? (
                <>
                  <RefreshCw size={17} className="freshness-spin" />
                  Analyzing Image...
                </>
              ) : (
                <>
                  <Sparkles size={17} />
                  Analyze Freshness
                </>
              )}
            </button>

            {file && (
              <button
                type="button"
                className="freshness-reset-button"
                onClick={resetAnalysis}
                disabled={loading}
              >
                Reset
              </button>
            )}
          </div>

          <div className="freshness-process-note">
            <ShieldCheck size={16} />
            <span>
              Your image is processed by the FoodVerse AI backend.
            </span>
          </div>
        </section>

        <section className="freshness-panel freshness-result-panel">
          <div className="freshness-panel-heading">
            <div className="freshness-heading-icon">
              <Eye size={19} />
            </div>

            <div>
              <h2>Analysis Results</h2>
              <p>Your AI-generated freshness assessment.</p>
            </div>
          </div>

          {!result && !loading && (
            <div className="freshness-empty-state">
              <div className="freshness-empty-icon">
                <FlaskConical size={31} />
              </div>

              <h3>Awaiting Analysis</h3>

              <p>
                Upload a food image and select Analyze Freshness
                to view its assessment here.
              </p>

              <div className="freshness-empty-steps">
                <span><b>01</b> Upload image</span>
                <span><b>02</b> AI inspection</span>
                <span><b>03</b> View results</span>
              </div>
            </div>
          )}

          {loading && (
            <div className="freshness-loading-state">
              <div className="freshness-loading-animation">
                <ScanLine size={32} />
              </div>

              <h3>Inspecting Your Food</h3>

              <p>
                AI is examining visible colors, surfaces,
                and freshness indicators.
              </p>

              <div className="freshness-loading-track">
                <span />
              </div>

              <span className="freshness-loading-caption">
                Please wait while the model processes your image.
              </span>
            </div>
          )}

          {result && (
            <motion.div
              className="freshness-result-content"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
            >
              {result.is_food_image === false ? (
                <div className="freshness-not-food">
                  <AlertTriangle size={22} />
                  <div>
                    <strong>Food image not detected</strong>
                    <p>
                      The AI did not identify this upload as a food image.
                      Try uploading a clear image of food.
                    </p>
                  </div>
                </div>
              ) : (
                <>
                  <div className={`freshness-status-card ${statusDetails.className}`}>
                    <div className="freshness-status-icon">
                      <StatusIcon size={25} />
                    </div>

                    <div className="freshness-status-copy">
                      <span>FRESHNESS ASSESSMENT</span>
                      <h3>{statusDetails.label}</h3>
                      <p>{result.food_name || 'Food identification unavailable'}</p>
                    </div>

                    {confidence !== null && (
                      <div className="freshness-confidence">
                        <strong>{confidence}%</strong>
                        <span>Confidence</span>
                      </div>
                    )}
                  </div>

                  {result.explanation && (
                    <div className="freshness-explanation">
                      <h3>
                        <Sparkles size={17} />
                        AI Explanation
                      </h3>
                      <p>{result.explanation}</p>
                    </div>
                  )}

                  {Array.isArray(result.visible_indicators) &&
                    result.visible_indicators.length > 0 && (
                      <div className="freshness-section">
                        <h3>
                          <Eye size={17} />
                          Visible Indicators
                        </h3>

                        <div className="freshness-indicator-list">
                          {result.visible_indicators.map((indicator, index) => (
                            <div
                              className="freshness-indicator"
                              key={`${indicator}-${index}`}
                            >
                              <CheckCircle2 size={15} />
                              <span>{indicator}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                </>
              )}

              {Array.isArray(result.safety_recommendations) &&
                result.safety_recommendations.length > 0 && (
                  <div className="freshness-section">
                    <h3>
                      <ShieldCheck size={17} />
                      Safety Recommendations
                    </h3>

                    <div className="freshness-recommendations">
                      {result.safety_recommendations.map((recommendation, index) => (
                        <div
                          className="freshness-recommendation"
                          key={`${recommendation}-${index}`}
                        >
                          <span className="freshness-recommendation-number">
                            {String(index + 1).padStart(2, '0')}
                          </span>
                          <p>{recommendation}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

              {Array.isArray(result.warnings) &&
                result.warnings.length > 0 && (
                  <div className="freshness-warning-box">
                    <AlertTriangle size={18} />
                    <div>
                      <strong>Warnings</strong>
                      {result.warnings.map((warning, index) => (
                        <p key={`${warning}-${index}`}>{warning}</p>
                      ))}
                    </div>
                  </div>
                )}

              {result.image_metadata && (
                <div className="freshness-metadata">
                  <h3>
                    <FileImage size={17} />
                    Image Information
                  </h3>

                  <div className="freshness-metadata-grid">
                    <div>
                      <span>File name</span>
                      <strong>{result.image_metadata.filename || 'N/A'}</strong>
                    </div>

                    <div>
                      <span>Format</span>
                      <strong>{result.image_metadata.original_format || 'N/A'}</strong>
                    </div>

                    <div>
                      <span>Dimensions</span>
                      <strong>
                        {result.image_metadata.width && result.image_metadata.height
                          ? `${result.image_metadata.width} × ${result.image_metadata.height}`
                          : 'N/A'}
                      </strong>
                    </div>

                    <div>
                      <span>File size</span>
                      <strong>
                        {formatFileSize(result.image_metadata.size_bytes)}
                      </strong>
                    </div>
                  </div>
                </div>
              )}

              <div className="freshness-analysis-footer">
                <div>
                  <span>Analysis ID</span>
                  <strong>#{result.analysis_id ?? 'N/A'}</strong>
                </div>

                <div>
                  <span>AI Model</span>
                  <strong>{result.model_used || 'N/A'}</strong>
                </div>

                <div>
                  <span>Assessment</span>
                  <strong>AI visual analysis</strong>
                </div>
              </div>

              {result.disclaimer && (
                <div className="freshness-disclaimer">
                  <Info size={17} />
                  <p>{result.disclaimer}</p>
                </div>
              )}

              <button
                type="button"
                className="freshness-new-analysis"
                onClick={resetAnalysis}
              >
                <RefreshCw size={16} />
                Start New Analysis
              </button>
            </motion.div>
          )}
        </section>
      </div>
    </div>
  )
}
