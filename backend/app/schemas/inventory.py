from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class InventoryCreate(BaseModel):
    food_name: str = Field(..., min_length=1, max_length=150)
    category: str = Field(..., max_length=100)

    quantity: float = Field(..., gt=0)
    unit: str = Field(..., max_length=30)

    purchase_date: Optional[date] = None
    expiry_date: date

    storage_location: Optional[str] = None
    notes: Optional[str] = None


class InventoryResponse(InventoryCreate):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)