"""Pydantic schemas for Module 2: Nutrition Estimation and Health Scoring."""

from typing import Literal
from pydantic import BaseModel, Field, field_validator

from app.schemas.food_recognition import FoodRecognitionResponse


class FoodNutritionInputItem(BaseModel):
    """Single food item submitted for nutrition lookup and portion scaling."""

    name: str = Field(..., min_length=1, max_length=150, description="Food item name to look up.")
    quantity: float = Field(
        default=1.0,
        gt=0.0,
        le=100.0,
        description="Number of servings/units (must be greater than 0).",
    )
    portion_grams: float | None = Field(
        default=None,
        gt=0.0,
        le=10000.0,
        description="User-confirmed weight in grams for one unit. Overrides visual estimates.",
    )
    portion_description: str | None = Field(
        default=None,
        max_length=120,
        description="Optional text description such as '1 bowl (~250g)' or '2 tbsp'.",
    )

    @field_validator("name")
    @classmethod
    def _strip_non_empty_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Food item name cannot be blank.")
        return cleaned


class NutritionEstimateRequest(BaseModel):
    """Request payload for POST /api/nutrition/estimate."""

    items: list[FoodNutritionInputItem] = Field(
        ...,
        min_length=1,
        max_length=30,
        description="One or more food items to estimate nutrition for.",
    )
    meal_title: str | None = Field(
        default=None,
        max_length=200,
        description="Optional dish or meal label for history logging.",
    )



class NutrientBreakdown(BaseModel):
    calories_kcal: float | None = Field(default=None, ge=0.0)
    protein_g: float | None = Field(default=None, ge=0.0)
    carbohydrates_g: float | None = Field(default=None, ge=0.0)
    fat_g: float | None = Field(default=None, ge=0.0)
    fiber_g: float | None = Field(default=None, ge=0.0)
    sugar_g: float | None = Field(default=None, ge=0.0)
    sodium_mg: float | None = Field(default=None, ge=0.0)
    saturated_fat_g: float | None = Field(default=None, ge=0.0)



class FoodNutritionItemResult(BaseModel):
    """Nutrition estimation details and provenance for a single food item."""

    requested_name: str
    matched_food_name: str | None = None
    data_source: Literal["usda_fdc", "open_food_facts", "unavailable"]
    source_status: Literal["verified_database", "crowdsourced_fallback", "unavailable"]
    source_id: str | None = None
    quantity: float
    effective_portion_grams: float
    portion_source: Literal[
        "user_confirmed",
        "parsed_from_estimate",
        "default_standard_serving",
    ]
    needs_portion_confirmation: bool
    portion_note: str
    nutrients: NutrientBreakdown | None = None
    lookup_notes: list[str] = Field(default_factory=list)


class HealthScoreCriterion(BaseModel):
    """Transparent breakdown of one rule contributing to the health score."""

    criterion: str
    observed_value: str
    target_range: str
    points_delta: int
    rationale: str


class HealthScoreReport(BaseModel):
    """Rule-based health score report with documented criteria."""

    score: int | None = Field(default=None, ge=0, le=100)
    base_score: int = 70
    rating_label: Literal["Excellent", "Good", "Moderate", "Needs Balance", "Unavailable"]
    explanation: str
    criteria_breakdown: list[HealthScoreCriterion] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class NutritionAnalysisResponse(BaseModel):
    """Complete nutrition estimation and health scoring response."""

    analysis_id: int | None = None
    meal_title: str
    is_estimate: bool = True
    is_complete: bool
    needs_portion_confirmation: bool
    items_with_data: int
    items_missing_data: int
    total_nutrients: NutrientBreakdown | None = None
    items: list[FoodNutritionItemResult]
    health_score: HealthScoreReport
    summary: str
    warnings: list[str] = Field(default_factory=list)
    disclaimer: str


class ImageNutritionAnalysisResponse(BaseModel):
    """Combined response for POST /api/nutrition/analyze-image."""

    recognition: FoodRecognitionResponse
    nutrition: NutritionAnalysisResponse | None = None
