"""Pydantic schemas for Module 1: Food Recognition and Classification."""

from typing import Literal
from pydantic import BaseModel, Field


class DetectedFoodItem(BaseModel):
    """Single food item or dish component detected in an uploaded image."""

    name: str = Field(..., description="Recognized food or ingredient name.")
    category: str = Field(
        default="other",
        description="Food category such as main_dish, side_dish, fruit, vegetable, beverage, dessert, condiment, or snack.",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model confidence score between 0.0 and 1.0.",
    )
    confidence_label: Literal["high", "medium", "low"] = Field(
        default="medium",
        description="Human-readable confidence band derived from confidence score.",
    )
    estimated_portion: str = Field(
        default="Visual estimate unavailable",
        description="Approximate visible portion size (visual estimate only).",
    )
    visual_cues: list[str] = Field(
        default_factory=list,
        description="Visible characteristics supporting the identification.",
    )


class GeminiFoodRecognitionOutput(BaseModel):
    """Structured JSON schema expected from Gemini vision analysis."""

    is_food_image: bool = Field(
        ...,
        description="True if the image clearly shows food, ingredients, or beverages.",
    )
    dish_name: str = Field(
        ...,
        description="Primary dish or meal name, or 'Non-food image' if no food is visible.",
    )
    cuisine_or_style: str = Field(
        default="Unknown",
        description="Likely cuisine or preparation style (e.g., Indian, Italian, Home-cooked).",
    )
    summary: str = Field(
        ...,
        description="Concise 1-3 sentence explanation of what is visible in the image.",
    )
    detected_items: list[DetectedFoodItem] = Field(
        default_factory=list,
        description="List of distinct food items or ingredients detected.",
    )
    dietary_observations: list[str] = Field(
        default_factory=list,
        description="High-level observations such as vegetarian-appearing, fried, dairy-containing, etc.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Any uncertainty notes, occlusions, or image quality limitations.",
    )


class ImageMetadata(BaseModel):
    """Validated metadata for the uploaded image."""

    filename: str
    original_format: str
    width: int
    height: int
    size_bytes: int


class ImageFeatureSummary(BaseModel):
    """Basic visual measurements extracted from the normalized image."""

    width: int
    height: int
    aspect_ratio: float
    average_rgb: list[float]
    brightness: float
    contrast: float
    saturation: float
    color_histogram: dict[str, list[int]]
    sharpness: float


class FoodRecognitionResponse(BaseModel):
    """API response returned by POST /api/food-recognition/analyze."""

    analysis_id: int | None = None
    is_food_image: bool
    dish_name: str
    cuisine_or_style: str
    summary: str
    detected_items: list[DetectedFoodItem]
    dietary_observations: list[str]
    warnings: list[str]
    image_metadata: ImageMetadata
    image_features: ImageFeatureSummary | None = None
    model_used: str
    disclaimer: str
    
