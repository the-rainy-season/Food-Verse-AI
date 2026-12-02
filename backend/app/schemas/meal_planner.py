
from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict


class MealPlanRequest(BaseModel):
    """Request parameters for generating a meal plan."""

    days: int = Field(default=7, ge=1, le=30)
    servings: int = Field(default=2, ge=1, le=20)

    dietary_preferences: List[str] = Field(default_factory=list)
    cuisine: Optional[str] = Field(default=None, max_length=100)

    max_cooking_time_minutes: Optional[int] = Field(
        default=None,
        ge=1,
        le=600,
    )

    meals_per_day: int = Field(default=3, ge=1, le=6)

    additional_instructions: Optional[str] = Field(
        default=None,
        max_length=1000,
    )


class PlannedMeal(BaseModel):
    """A single meal in the generated meal plan."""

    meal_type: str = Field(min_length=1)
    title: str = Field(min_length=1)
    description: str = ""

    ingredients: List[str] = Field(min_length=3)

    preparation_time_minutes: int = Field(
        default=0,
        ge=0,
    )

    cooking_time_minutes: int = Field(
        default=0,
        ge=0,
    )

    instructions: List[str] = Field(min_length=4)
    dietary_notes: List[str] = Field(default_factory=list)


class MealPlanDay(BaseModel):
    """Meals scheduled for one day."""

    day: int = Field(ge=1)
    day_name: str = Field(min_length=1)

    meals: List[PlannedMeal] = Field(min_length=1)


class MealPlanResponse(BaseModel):
    """Complete generated meal plan response."""

    model_config = ConfigDict(from_attributes=True)

    plan_title: str = Field(min_length=1)
    total_days: int = Field(ge=1)
    servings: int = Field(ge=1)

    dietary_preferences: List[str] = Field(default_factory=list)
    cuisine: Optional[str] = None

    days: List[MealPlanDay] = Field(min_length=1)

    summary: Optional[str] = None
    model_used: Optional[str] = None
    analysis_id: Optional[int] = None
    disclaimer: Optional[str] = None
