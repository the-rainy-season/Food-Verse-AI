
import { useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Camera,
  CheckCircle2,
  Clock3,
  Eye,
  EyeOff,
  FileImage,
  FileVideo,
  History,
  Info,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Upload,
  Video,
  X,
  Hand,
  Utensils,
  SprayCan,
  Scissors,
} from 'lucide-react'

import {
  analyzeHygieneImage,
  analyzeHygieneVideo,
  getRecentHygiene,
  getHygieneReport,
} from '../services/api'

const CATEGORY_CONFIG = [
  {
    key: 'gloves_usage',
    label: 'Gloves Usage',
    description: 'Visible use of protective gloves during food handling.',
    Icon: Hand,
  },
  {
    key: 'hair_protection',
    label: 'Hair Protection',
    description: 'Visible use of hairnets, caps, or other hair restraints.',
    Icon: Scissors,
  },
  {
    key: 'food_handling',
    label: 'Food Handling',
    description: 'Visible food handling practices in the sampled material.',
    Icon: Utensils,
  },
  {
    key: 'kitchen_cleanliness',
    label: 'Kitchen Cleanliness',
    description: 'Visible cleanliness of preparation areas and surfaces.',
    Icon: SprayCan,
  },
  {
    key: 'cross_contamination_prevention',
    label: 'Cross-contamination',
    description: 'Visible practices that may help prevent cross-contamination.',
    Icon: ShieldCheck,
  },
]

function unwrapResponse(response) {
  let result = response

  for (let i = 0; i < 3; i += 1) {
    if (
      result &&
      typeof result === 'object' &&
      !Array.isArray(result) &&
      result.data &&
      typeof result.data === 'object'
    ) {
      result = result.data
    } else {
      break
    }
  }

  return result || {}
}

function asArray(value) {
  return Array.isArray(value) ? value : []
}

function formatLabel(value) {
  return String(value)
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return String(value)

  return date.toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

function formatFileSize(bytes) {
  if (!Number.isFinite(bytes)) return ''

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function getStatusInfo(status) {
  const normalized = String(status || '')
    .toLowerCase()
    .replace(/[\s-]+/g, '_')

  if (normalized === 'observed' || normalized === 'positive') {
    return {
      label: 'Observed',
      className: 'observed',
      Icon: Eye,
      description: 'Positive visual evidence was observed.',
    }
  }

  if (
    normalized === 'issue_detected' ||
    normalized === 'issue' ||
    normalized === 'violation' ||
    normalized === 'negative'
  ) {
    return {
      label: 'Issue detected',
      className: 'issue',
      Icon: AlertTriangle,
      description: 'The analysis reported a visible issue.',
    }
  }

  if (
    normalized === 'not_observable' ||
    normalized === 'unobservable' ||
    normalized === 'insufficient_evidence'
  ) {
    return {
      label: 'Not observable',
      className: 'unobservable',
      Icon: EyeOff,
      description:
        'There was not enough visible evidence to assess this category.',
    }
  }

  return {
    label: status ? formatLabel(status) : 'Unknown',
    className: 'unknown',
    Icon: Info,
    description: 'No recognized category status was returned.',
  }
}

// Safely normalize the evidence counts returned by the backend.
function getEvidenceCounts(evidence) {
  const toCount = (value) => {
    if (value === null || value === undefined || value === '') return 0

    const number = Number(value)

    return Number.isFinite(number) && number >= 0 ? number : 0
  }

  return {
    observed: toCount(evidence?.observed_frames),
    issues: toCount(evidence?.issue_frames),
    unobservable: toCount(evidence?.unobservable_frames),
    total: toCount(evidence?.total_frames),
  }
}

// Determine category status using frame-level evidence when available.
function getCategoryStatus(observation, counts, hasEvidence) {
  if (!hasEvidence) {
    return getStatusInfo(observation)
  }

  const { observed, issues, unobservable } = counts

  if (issues > 0 && observed > 0) {
    return {
      label: 'Mixed evidence',
      className: 'mixed',
      Icon: AlertTriangle,
      description:
        'Both positive visual evidence and reported issues appear in the sampled material.',
    }
  }

  if (issues > 0) {
    return {
      label: 'Issue detected',
      className: 'issue',
      Icon: AlertTriangle,
      description: 'The analysis reported one or more visible issues.',
    }
  }

  if (observed > 0 && unobservable > 0) {
    return {
      label: 'Partially observed',
      className: 'partial',
      Icon: Eye,
      description:
        'Positive visual evidence was found in some frames, while other frames did not provide enough evidence.',
    }
  }

  if (observed > 0) {
    return {
      label: 'Observed',
      className: 'observed',
      Icon: Eye,
      description:
        'Positive visual evidence was reported in the sampled material.',
    }
  }

  if (unobservable > 0 || counts.total > 0) {
    return {
      label: 'Not observable',
      className: 'unobservable',
      Icon: EyeOff,
      description:
        'There was not enough visible evidence to assess this category. This is not itself a reported hygiene violation.',
    }
  }

  return getStatusInfo(observation)
}

function JsonValue({ value }) {
  if (value === null || value === undefined) {
    return <span className="hm-muted">Not available</span>
  }

  if (typeof value === 'boolean') {
    return <span>{value ? 'Yes' : 'No'}</span>
  }

  if (typeof value === 'string' || typeof value === 'number') {
    return <span>{String(value)}</span>
  }

  if (Array.isArray(value)) {
    if (!value.length) return <span className="hm-muted">None reported</span>

    return (
      <ul className="hm-json-list">
        {value.map((item, index) => (
          <li key={index}>
            <JsonValue value={item} />
          </li>
        ))}
      </ul>
    )
  }

  if (typeof value === 'object') {
    const entries = Object.entries(value)

    if (!entries.length) return <span className="hm-muted">No details</span>

    return (
      <div className="hm-nested-object">
        {entries.map(([key, item]) => (
          <div className="hm-json-entry" key={key}>
            <span className="hm-json-key">{formatLabel(key)}</span>
            <div className="hm-json-value">
              <JsonValue value={item} />
            </div>
          </div>
        ))}
      </div>
    )
  }

  return <span>{String(value)}</span>
}

function CategoryCard({ category, observation, evidence }) {
  const counts = getEvidenceCounts(evidence)

  const hasEvidence =
    evidence &&
    typeof evidence === 'object' &&
    [
      evidence.observed_frames,
      evidence.issue_frames,
      evidence.unobservable_frames,
      evidence.total_frames,
    ].some((value) => value !== null && value !== undefined)

  const status = getCategoryStatus(observation, counts, hasEvidence)
  const StatusIcon = status.Icon

  const distributionTotal =
    counts.observed + counts.issues + counts.unobservable

  const observedWidth = distributionTotal
    ? (counts.observed / distributionTotal) * 100
    : 0

  const issueWidth = distributionTotal
    ? (counts.issues / distributionTotal) * 100
    : 0

  const unobservableWidth = distributionTotal
    ? (counts.unobservable / distributionTotal) * 100
    : 0

  const displayedTotal = counts.total || distributionTotal

  return (
    <article className="hm-category-card">
      <div className="hm-category-top">
        <div className="hm-category-icon">
          <category.Icon size={19} />
        </div>

        <span className={`hm-status-chip ${status.className}`}>
          <StatusIcon size={13} />
          {status.label}
        </span>
      </div>

      <h3>{category.label}</h3>
      <p className="hm-category-description">{category.description}</p>

      <div className="hm-category-status-text">
        {status.description}
      </div>

      <div className="hm-evidence-counts">
        <div>
          <strong>{hasEvidence ? counts.observed : '—'}</strong>
          <span>Observed</span>
        </div>

        <div>
          <strong>{hasEvidence ? counts.issues : '—'}</strong>
          <span>Issues</span>
        </div>

        <div>
          <strong>{hasEvidence ? counts.unobservable : '—'}</strong>
          <span>Unobservable</span>
        </div>
      </div>

      {hasEvidence && distributionTotal > 0 && (
        <div className="hm-evidence-distribution">
          <div className="hm-distribution-heading">
            <strong>Evidence distribution</strong>
            <span>
              {counts.total > 0
                ? `${counts.total} sampled frame${counts.total === 1 ? '' : 's'}`
                : `${distributionTotal} classified frame${distributionTotal === 1 ? '' : 's'}`}
            </span>
          </div>

          <div
            className="hm-distribution-bar"
            role="img"
            aria-label={`${counts.observed} observed, ${counts.issues} issue, and ${counts.unobservable} unobservable frames`}
          >
            {counts.observed > 0 && (
              <span
                className="hm-distribution-segment observed"
                style={{ width: `${observedWidth}%` }}
              />
            )}

            {counts.issues > 0 && (
              <span
                className="hm-distribution-segment issue"
                style={{ width: `${issueWidth}%` }}
              />
            )}

            {counts.unobservable > 0 && (
              <span
                className="hm-distribution-segment unobservable"
                style={{ width: `${unobservableWidth}%` }}
              />
            )}
          </div>

          <div className="hm-distribution-legend">
            <span>
              <i className="observed" />
              Observed
            </span>

            <span>
              <i className="issue" />
              Issues
            </span>

            <span>
              <i className="unobservable" />
              Unobservable
            </span>
          </div>
        </div>
      )}

      <div className="hm-evidence-total">
        {hasEvidence
          ? `Evidence summary: ${displayedTotal} sampled frame${displayedTotal === 1 ? '' : 's'}`
          : 'Evidence counts unavailable'}
      </div>
    </article>
  )
}

function InsightPanel({ title, items, type, emptyText, Icon }) {
  const list = asArray(items)

  return (
    <section className={`hm-insight-panel ${type}`}>
      <div className="hm-insight-heading">
        <div className="hm-insight-icon">
          <Icon size={17} />
        </div>
        <h3>{title}</h3>
        <span className="hm-insight-count">{list.length}</span>
      </div>

      {list.length ? (
        <ul>
          {list.map((item, index) => (
            <li key={index}>
              <span className="hm-insight-bullet" />
              <div>
                <JsonValue value={item} />
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="hm-insight-empty">{emptyText}</p>
      )}
    </section>
  )
}

function FrameTimeline({ frames }) {
  const list = asArray(frames)

  if (!list.length) return null

  return (
    <section className="hm-section">
      <div className="hm-section-heading">
        <div>
          <span className="hm-section-eyebrow">VIDEO REVIEW</span>
          <h3>Sampled frame timeline</h3>
          <p>Observations returned for each sampled video frame.</p>
        </div>
        <span className="hm-frame-count">{list.length} frames</span>
      </div>

      <div className="hm-frame-timeline">
        {list.map((frame, index) => {
          const observations = frame?.observations || {}
          const positives = asArray(frame?.positive_observations)
          const issues = asArray(frame?.issues_detected)
          const timestamp = Number(frame?.timestamp_seconds)

          return (
            <article
              className="hm-frame-card"
              key={frame?.frame_number ?? index}
            >
              <div className="hm-frame-marker">
                <span>{index + 1}</span>
              </div>

              <div className="hm-frame-content">
                <div className="hm-frame-heading">
                  <strong>
                    Frame {frame?.frame_number ?? index + 1}
                  </strong>
                  <span>
                    <Clock3 size={12} />
                    {Number.isFinite(timestamp)
                      ? `${timestamp.toFixed(1)} sec`
                      : 'Timestamp unavailable'}
                  </span>
                </div>

                {Object.keys(observations).length > 0 && (
                  <div className="hm-frame-observations">
                    {Object.entries(observations).map(([key, value]) => {
                      const status = getStatusInfo(value)

                      return (
                        <div className="hm-frame-observation" key={key}>
                          <span>{formatLabel(key)}</span>
                          <span className={`hm-status-chip ${status.className}`}>
                            {status.label}
                          </span>
                        </div>
                      )
                    })}
                  </div>
                )}

                {positives.length > 0 && (
                  <div className="hm-frame-note positive">
                    <CheckCircle2 size={14} />
                    <div>
                      {positives.map((item, itemIndex) => (
                        <p key={itemIndex}>
                          <JsonValue value={item} />
                        </p>
                      ))}
                    </div>
                  </div>
                )}

                {issues.length > 0 && (
                  <div className="hm-frame-note issue">
                    <AlertTriangle size={14} />
                    <div>
                      {issues.map((item, itemIndex) => (
                        <p key={itemIndex}>
                          <JsonValue value={item} />
                        </p>
                      ))}
                    </div>
                  </div>
                )}

                {!Object.keys(observations).length &&
                  !positives.length &&
                  !issues.length && (
                    <p className="hm-muted">
                      No frame details were returned.
                    </p>
                  )}
              </div>
            </article>
          )
        })}
      </div>
    </section>
  )
}

function HygieneReport({ result, onReset }) {
  if (!result || typeof result !== 'object') return null

  const observations = result.observations || {}
  const evidence = result.evidence_summary || {}
  const recommendations = asArray(result.recommendations)
  const positives = asArray(result.positive_observations)
  const issues = asArray(result.issues_detected)
  const warnings = asArray(result.warnings)
  const frameResults = asArray(result.frame_results)

  const status = getStatusInfo(result.hygiene_status)
  const StatusIcon = status.Icon
  const score = result.hygiene_score
  const hasScore = score !== null && score !== undefined && score !== ''

  return (
    <div className="hm-report">
      <div className="hm-result-topline">
        <span>ANALYSIS REPORT</span>
        {onReset && (
          <button type="button" onClick={onReset}>
            <X size={14} />
            Close report
          </button>
        )}
      </div>

      <div className="hm-overview-card">
        <div className="hm-overview-main">
          <div className="hm-overview-label">
            <ShieldCheck size={16} />
            Hygiene assessment
          </div>

          <div className="hm-overview-status">
            <span className={`hm-status-chip large ${status.className}`}>
              <StatusIcon size={15} />
              {status.label}
            </span>
          </div>

          <p>
            {result.explanation ||
              'The analysis report does not include an explanation.'}
          </p>
        </div>

        <div className="hm-score-block">
          <span>Hygiene score</span>
          <strong>{hasScore ? result.hygiene_score : '—'}</strong>
          <small>
            {hasScore ? 'Score returned by analysis' : 'Insufficient evidence'}
          </small>
        </div>
      </div>

      <div className="hm-metric-grid">
        <div className="hm-metric-card">
          <span>Analysis ID</span>
          <strong>{result.analysis_id ?? '—'}</strong>
        </div>

        <div className="hm-metric-card">
          <span>Input type</span>
          <strong>
            {result.input_type ? formatLabel(result.input_type) : '—'}
          </strong>
        </div>

        <div className="hm-metric-card">
          <span>Frames analyzed</span>
          <strong>{result.frames_analyzed ?? '—'}</strong>
        </div>

        <div className="hm-metric-card">
          <span>Analysis date</span>
          <strong>{formatDate(result.created_at)}</strong>
        </div>
      </div>

      <section className="hm-section">
        <div className="hm-section-heading">
          <div>
            <span className="hm-section-eyebrow">CATEGORY BREAKDOWN</span>
            <h3>Hygiene evidence</h3>
            <p>Visual evidence reported for each hygiene category.</p>
          </div>
        </div>

        <div className="hm-category-grid">
          {CATEGORY_CONFIG.map((category) => (
            <CategoryCard
              key={category.key}
              category={category}
              observation={observations[category.key]}
              evidence={evidence[category.key]}
            />
          ))}
        </div>
      </section>

      <div className="hm-insights-grid">
        <InsightPanel
          title="Positive observations"
          items={positives}
          type="positive"
          emptyText="No positive observations were returned."
          Icon={CheckCircle2}
        />

        <InsightPanel
          title="Issues detected"
          items={issues}
          type="issue"
          emptyText="No issues were reported by this analysis."
          Icon={AlertTriangle}
        />

        <InsightPanel
          title="Recommendations"
          items={recommendations}
          type="recommendation"
          emptyText="No recommendations were returned."
          Icon={Sparkles}
        />

        <InsightPanel
          title="Warnings"
          items={warnings}
          type="warning"
          emptyText="No warnings were returned."
          Icon={Info}
        />
      </div>

      <FrameTimeline frames={frameResults} />

      <section className="hm-metadata">
        <div>
          <span>AI model</span>
          <strong>{result.model_used || 'Not provided'}</strong>
        </div>

        <div>
          <span>Analysis timestamp</span>
          <strong>{result.created_at || 'Not provided'}</strong>
        </div>
      </section>

      <div className="hm-disclaimer">
        <Info size={16} />
        <p>
          This report reflects visual evidence in the uploaded image or sampled
          video frames only. “Observed” means positive visual evidence was
          reported; it does not certify compliance or food safety. The analysis
          cannot verify invisible contamination, microorganisms, or activities
          that were not captured.
        </p>
      </div>

      <details className="hm-raw-data">
        <summary>View raw API response</summary>
        <pre>{JSON.stringify(result, null, 2)}</pre>
      </details>
    </div>
  )
}

function extractHistoryItems(response) {
  const data = unwrapResponse(response)

  if (Array.isArray(data)) return data
  if (Array.isArray(data?.items)) return data.items
  if (Array.isArray(data?.results)) return data.results
  if (Array.isArray(data?.analyses)) return data.analyses
  if (Array.isArray(data?.history)) return data.history

  return []
}

function getRecordId(record) {
  return record?.analysis_id ?? record?.id ?? record?.report_id
}

export default function HygieneMonitor() {
  const [activeTab, setActiveTab] = useState('image')
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [selectedReport, setSelectedReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [reportLoading, setReportLoading] = useState(false)
  const [error, setError] = useState('')
  const [historyError, setHistoryError] = useState('')
  const fileInputRef = useRef(null)

  const isVideoTab = activeTab === 'video'

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl('')
      return undefined
    }

    const url = URL.createObjectURL(selectedFile)
    setPreviewUrl(url)

    return () => {
      URL.revokeObjectURL(url)
    }
  }, [selectedFile])

  useEffect(() => {
    if (activeTab === 'history') {
      loadHistory()
    }

    // History is loaded when the user opens its tab.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab])

  function clearSelectedFile() {
    setSelectedFile(null)
    setPreviewUrl('')
    setResult(null)
    setError('')

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  function changeTab(tab) {
    setActiveTab(tab)
    setError('')
    setResult(null)
    setSelectedReport(null)
    setSelectedFile(null)
    setPreviewUrl('')

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  function handleFile(file) {
    if (!file) return

    const isImage = file.type.startsWith('image/')
    const isVideo = file.type.startsWith('video/')

    if (isVideoTab && !isVideo) {
      setError('Please select a valid video file.')
      return
    }

    if (!isVideoTab && !isImage) {
      setError('Please select a valid image file.')
      return
    }

    const maxSize = isVideoTab
      ? 100 * 1024 * 1024
      : 10 * 1024 * 1024

    if (file.size > maxSize) {
      setError(
        isVideoTab
          ? 'Video size must not exceed 100 MB.'
          : 'Image size must not exceed 10 MB.'
      )
      return
    }

    setSelectedFile(file)
    setResult(null)
    setSelectedReport(null)
    setError('')
  }

  function handleFileInput(event) {
    handleFile(event.target.files?.[0])
  }

  function handleDrop(event) {
    event.preventDefault()
    handleFile(event.dataTransfer.files?.[0])
  }

  async function runAnalysis() {
    if (!selectedFile || loading) return

    setLoading(true)
    setError('')
    setResult(null)

    try {
      const response = isVideoTab
        ? await analyzeHygieneVideo(selectedFile)
        : await analyzeHygieneImage(selectedFile)

      const data = unwrapResponse(response)

      if (!data || typeof data !== 'object' || Array.isArray(data)) {
        throw new Error('The server returned an invalid analysis response.')
      }

      setResult(data)
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
        err?.response?.data?.message ||
        err?.message ||
        'Unable to analyze this file. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  async function loadHistory() {
    setHistoryLoading(true)
    setHistoryError('')

    try {
      const response = await getRecentHygiene(20)
      setHistory(extractHistoryItems(response))
    } catch (err) {
      setHistoryError(
        err?.response?.data?.detail ||
        err?.message ||
        'Unable to load hygiene analysis history.'
      )
    } finally {
      setHistoryLoading(false)
    }
  }

  async function openReport(record) {
    const id = getRecordId(record)

    if (id === undefined || id === null) {
      setHistoryError('This history item does not contain an analysis ID.')
      return
    }

    setReportLoading(true)
    setHistoryError('')
    setSelectedReport(null)

    try {
      const response = await getHygieneReport(id)
      const data = unwrapResponse(response)

      if (!data || typeof data !== 'object' || Array.isArray(data)) {
        throw new Error('The server returned an invalid report.')
      }

      setSelectedReport(data)
    } catch (err) {
      setHistoryError(
        err?.response?.data?.detail ||
        err?.message ||
        'Unable to retrieve this analysis report.'
      )
    } finally {
      setReportLoading(false)
    }
  }

  return (
    <div className="hm-workspace">
      <header className="hm-header">
        <div>
          <div className="hm-eyebrow">
            <ShieldCheck size={14} />
            FOOD SAFETY INTELLIGENCE
          </div>

          <h1>Hygiene Monitor</h1>

          <p>
            Analyze visible food-handling and kitchen hygiene indicators from
            images and videos, with evidence summaries and recommendations.
          </p>
        </div>

        <div className="hm-header-icon">
          <ShieldCheck size={30} />
        </div>
      </header>

      <div className="hm-notice">
        <Info size={17} />
        <p>
          AI visual assessment is an aid, not a food-safety certification.
          Unobservable evidence is not treated as a hygiene violation, and a
          positive visual observation does not prove that an area or food item
          is free from contamination.
        </p>
      </div>

      <nav className="hm-tabs" aria-label="Hygiene monitor sections">
        <button
          type="button"
          className={activeTab === 'image' ? 'active' : ''}
          onClick={() => changeTab('image')}
        >
          <FileImage size={16} />
          Image Analysis
        </button>

        <button
          type="button"
          className={activeTab === 'video' ? 'active' : ''}
          onClick={() => changeTab('video')}
        >
          <FileVideo size={16} />
          Video Analysis
        </button>

        <button
          type="button"
          className={activeTab === 'history' ? 'active' : ''}
          onClick={() => changeTab('history')}
        >
          <History size={16} />
          Analysis History
        </button>
      </nav>

      {activeTab !== 'history' ? (
        <div className="hm-content-grid">
          <section className="hm-panel">
            <div className="hm-panel-title">
              <div className="hm-panel-icon">
                {isVideoTab ? <Video size={20} /> : <Camera size={20} />}
              </div>

              <div>
                <h2>{isVideoTab ? 'Upload a video' : 'Upload an image'}</h2>
                <p>
                  {isVideoTab
                    ? 'Review sampled frames from a kitchen or food-handling video.'
                    : 'Inspect visible hygiene indicators in a kitchen image.'}
                </p>
              </div>
            </div>

            <input
              ref={fileInputRef}
              type="file"
              accept={isVideoTab ? 'video/*' : 'image/*'}
              hidden
              onChange={handleFileInput}
            />

            <div
              className={`hm-upload-zone ${selectedFile ? 'has-file' : ''}`}
              role="button"
              tabIndex={0}
              aria-label={`Choose ${isVideoTab ? 'video' : 'image'} file`}
              onClick={() => {
                if (!selectedFile && !loading) {
                  fileInputRef.current?.click()
                }
              }}
              onKeyDown={(event) => {
                if (
                  !selectedFile &&
                  !loading &&
                  (event.key === 'Enter' || event.key === ' ')
                ) {
                  event.preventDefault()
                  fileInputRef.current?.click()
                }
              }}
              onDragOver={(event) => event.preventDefault()}
              onDrop={handleDrop}
            >
              {!selectedFile ? (
                <div className="hm-upload-content">
                  <div className="hm-upload-icon">
                    <Upload size={25} />
                  </div>

                  <h3>Drop your {isVideoTab ? 'video' : 'image'} here</h3>
                  <p>or click to browse your device</p>

                  <span>
                    {isVideoTab
                      ? 'MP4, MOV, AVI and other supported video formats · Max 100 MB'
                      : 'JPG, PNG, WEBP and other supported image formats · Max 10 MB'}
                  </span>
                </div>
              ) : (
                <div className="hm-selected-file">
                  {previewUrl ? (
                    isVideoTab ? (
                      <video
                        className="hm-video-preview"
                        src={previewUrl}
                        controls
                        onClick={(event) => event.stopPropagation()}
                      />
                    ) : (
                      <img
                        src={previewUrl}
                        alt="Selected hygiene analysis preview"
                        className="hm-image-preview"
                      />
                    )
                  ) : (
                    <div className="hm-preview-loading">
                      <LoaderCircle size={24} className="hm-spin" />
                      Preparing preview...
                    </div>
                  )}

                  <div className="hm-file-overlay">
                    <span>
                      {isVideoTab
                        ? <FileVideo size={15} />
                        : <FileImage size={15} />}
                      {selectedFile.name}
                    </span>

                    <button
                      type="button"
                      aria-label="Remove selected file"
                      onClick={(event) => {
                        event.stopPropagation()
                        clearSelectedFile()
                      }}
                    >
                      <X size={16} />
                    </button>
                  </div>
                </div>
              )}
            </div>

            {selectedFile && (
              <div className="hm-file-info">
                <div className="hm-file-info-icon">
                  {isVideoTab
                    ? <FileVideo size={18} />
                    : <FileImage size={18} />}
                </div>

                <div>
                  <strong>{selectedFile.name}</strong>
                  <span>{formatFileSize(selectedFile.size)}</span>
                </div>

                <CheckCircle2 size={18} />
              </div>
            )}

            <div className="hm-actions">
              <button
                type="button"
                className="hm-primary-button"
                onClick={runAnalysis}
                disabled={!selectedFile || loading}
              >
                {loading ? (
                  <>
                    <LoaderCircle size={16} className="hm-spin" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Sparkles size={16} />
                    Analyze {isVideoTab ? 'Video' : 'Image'}
                  </>
                )}
              </button>

              <button
                type="button"
                className="hm-secondary-button"
                onClick={clearSelectedFile}
                disabled={!selectedFile || loading}
              >
                <RefreshCw size={15} />
                Reset
              </button>
            </div>

            <div className="hm-processing-note">
              <Activity size={14} />
              Analysis is based on visual evidence available in the uploaded file.
            </div>

            {loading && (
              <div className="hm-progress-note">
                <LoaderCircle size={17} className="hm-spin" />
                <div>
                  <strong>Analyzing visual evidence</strong>
                  <span>
                    This may take a little time depending on the file size.
                  </span>
                </div>
              </div>
            )}

            {error && (
              <div className="hm-error" role="alert">
                <AlertTriangle size={16} />
                <span>{error}</span>
              </div>
            )}
          </section>

          <section className="hm-panel hm-results-panel">
            {result ? (
              <HygieneReport
                result={result}
                onReset={() => setResult(null)}
              />
            ) : loading ? (
              <div className="hm-state">
                <LoaderCircle
                  size={38}
                  className="hm-large-spin hm-spin"
                />
                <h3>Analyzing hygiene indicators</h3>
                <p>
                  The AI model is reviewing the visible evidence. Your report
                  will appear here when processing is complete.
                </p>
              </div>
            ) : (
              <div className="hm-state">
                <div className="hm-empty-icon">
                  <ShieldCheck size={34} />
                </div>

                <h3>Your hygiene report will appear here</h3>
                <p>
                  Upload an image or video and start an analysis to view
                  category-level evidence, observations, and recommendations.
                </p>
              </div>
            )}
          </section>
        </div>
      ) : (
        <section className="hm-panel hm-history-panel">
          <div className="hm-panel-title">
            <div className="hm-panel-icon">
              <History size={20} />
            </div>

            <div>
              <h2>Analysis History</h2>
              <p>Review previous image and video hygiene assessments.</p>
            </div>

            <button
              type="button"
              className="hm-refresh-button"
              onClick={loadHistory}
              disabled={historyLoading}
              aria-label="Refresh history"
            >
              <RefreshCw
                size={16}
                className={historyLoading ? 'hm-spin' : ''}
              />
            </button>
          </div>

          {historyError && (
            <div className="hm-error" role="alert">
              <AlertTriangle size={16} />
              <span>{historyError}</span>
            </div>
          )}

          {historyLoading ? (
            <div className="hm-state compact">
              <LoaderCircle
                size={30}
                className="hm-large-spin hm-spin"
              />
              <h3>Loading analysis history</h3>
              <p>Please wait while previous reports are retrieved.</p>
            </div>
          ) : history.length ? (
            <div className="hm-history-layout">
              <div className="hm-history-list">
                {history.map((record, index) => {
                  const id = getRecordId(record)
                  const type = String(
                    record?.input_type || 'image'
                  ).toLowerCase()
                  const isVideo = type === 'video'

                  return (
                    <article
                      className="hm-history-item"
                      key={id ?? index}
                    >
                      <div className="hm-history-icon">
                        {isVideo
                          ? <FileVideo size={19} />
                          : <FileImage size={19} />}
                      </div>

                      <div className="hm-history-info">
                        <strong>
                          {isVideo ? 'Video Analysis' : 'Image Analysis'}
                          {id !== undefined && id !== null ? ` · #${id}` : ''}
                        </strong>

                        <span>{formatDate(record?.created_at)}</span>

                        <span>
                          Status: {record?.hygiene_status
                            ? formatLabel(record.hygiene_status)
                            : 'Not provided'}
                        </span>
                      </div>

                      <button
                        type="button"
                        onClick={() => openReport(record)}
                        disabled={reportLoading}
                      >
                        View Report
                      </button>
                    </article>
                  )
                })}
              </div>

              {reportLoading && (
                <div className="hm-report-loading">
                  <LoaderCircle size={16} className="hm-spin" />
                  Retrieving report...
                </div>
              )}

              {selectedReport && (
                <div className="hm-selected-report">
                  <HygieneReport
                    result={selectedReport}
                    onReset={() => setSelectedReport(null)}
                  />
                </div>
              )}
            </div>
          ) : (
            <div className="hm-state compact">
              <div className="hm-empty-icon">
                <History size={30} />
              </div>

              <h3>No analysis history found</h3>
              <p>
                Completed hygiene image and video assessments will appear here.
              </p>
            </div>
          )}
        </section>
      )}
    </div>
  )
}
