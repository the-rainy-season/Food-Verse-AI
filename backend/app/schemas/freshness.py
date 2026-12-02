
"""Pydantic schemas for Module 3: Food Freshness Assessment."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.food_recognition import ImageMetadata


FreshnessStatus = Literal[
    "appears_fresh",
    "possible_deterioration",
    "visible_spoilage_indicators",
    "inconclusive",
]


class GeminiFreshnessOutput(BaseModel):
    """Structured visual assessment returned by Gemini."""

    is_food_image: bool
    food_name: str = Field(description="Visible food name, or Unknown")
    freshness_status: FreshnessStatus
    confidence: float = Field(ge=0.0, le=1.0)
    visible_indicators: list[str] = Field(default_factory=list)
    explanation: str
    safety_recommendations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class FreshnessAnalysisResponse(BaseModel):
    """API response for a food freshness assessment."""

    analysis_id: int | None = None
    is_food_image: bool
    food_name: str
    freshness_status: FreshnessStatus
    confidence: float = Field(ge=0.0, le=1.0)
    visible_indicators: list[str]
    explanation: str
    safety_recommendations: list[str]
    warnings: list[str]
    image_metadata: ImageMetadata
    model_used: str
    disclaimer: str
