
"""Pydantic schemas for temperature monitoring."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


TemperatureCategory = Literal[
    "refrigerated",
    "animal_origin_refrigerated",
    "frozen",
    "hot_hold_vegetarian",
    "hot_hold_non_vegetarian",
]


class TemperatureRecordCreate(BaseModel):
    food_name: str = Field(min_length=1, max_length=255)
    category: TemperatureCategory
    temperature_c: float = Field(ge=-100, le=200)
    location: str | None = Field(default=None, max_length=255)
    notes: str | None = None


class TemperatureRecordResponse(BaseModel):
    id: int
    food_name: str
    category: str
    temperature_c: float
    status: Literal["safe", "alert"]
    threshold_description: str
    location: str | None
    notes: str | None
    recorded_at: datetime

    model_config = {"from_attributes": True}
