
"""Pydantic schemas for Restaurant Hygiene Detection."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class HygieneEvidence(str, Enum):
    """Visual evidence states for hygiene assessment."""

    OBSERVED = "observed"
    ISSUE_DETECTED = "issue_detected"
    NOT_OBSERVABLE = "not_observable"


class HygieneStatus(str, Enum):
    """Overall hygiene assessment."""

    EXCELLENT = "excellent"
    GOOD = "good"
    NEEDS_IMPROVEMENT = "needs_improvement"
    POOR = "poor"
    INCONCLUSIVE = "inconclusive"


class HygieneObservations(BaseModel):
    """Structured visual observations."""

    gloves_usage: HygieneEvidence
    hair_protection: HygieneEvidence
    food_handling: HygieneEvidence
    kitchen_cleanliness: HygieneEvidence
    cross_contamination_prevention: HygieneEvidence


class HygieneEvidenceSummary(BaseModel):
    """Evidence counts across sampled video frames."""

    observed_frames: int = Field(default=0, ge=0)
    issue_frames: int = Field(default=0, ge=0)
    unobservable_frames: int = Field(default=0, ge=0)
    total_frames: int = Field(default=0, ge=0)


class HygieneAIOutput(BaseModel):
    """Structured response expected from Ollama."""

    observations: HygieneObservations
    positive_observations: list[str] = Field(default_factory=list)
    issues_detected: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    explanation: str


class HygieneFrameResult(BaseModel):
    """Hygiene assessment for an individual video frame."""

    timestamp_seconds: float = Field(ge=0)
    observations: HygieneObservations
    issues_detected: list[str] = Field(default_factory=list)
    positive_observations: list[str] = Field(default_factory=list)


class HygieneAnalysisResponse(BaseModel):
    """Final image or video hygiene analysis response."""

    analysis_id: int | None = None
    input_type: str
    hygiene_score: float | None = Field(default=None, ge=0, le=100)
    hygiene_status: HygieneStatus
    observations: HygieneObservations

    evidence_summary: dict[str, HygieneEvidenceSummary] = Field(
        default_factory=dict
    )

    positive_observations: list[str] = Field(default_factory=list)
    issues_detected: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    explanation: str
    frame_results: list[HygieneFrameResult] = Field(default_factory=list)
    frames_analyzed: int = 0
    model_used: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
