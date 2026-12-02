
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    Text,
)

from app.core.database import Base


class FoodInventory(Base):
    __tablename__ = "food_inventory"

    id = Column(Integer, primary_key=True, index=True)

    food_name = Column(String(150), nullable=False)
    category = Column(String(100), nullable=False)

    quantity = Column(Float, nullable=False)
    unit = Column(String(30), nullable=False)

    purchase_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=False)

    storage_location = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
