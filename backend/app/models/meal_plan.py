
"""Database model for generated meal plans."""

from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    JSON,
    String,
    Text,
)

from app.core.database import Base


class MealPlan(Base):
    """Store generated meal plans."""

    __tablename__ = "meal_plans"

    id = Column(Integer, primary_key=True, index=True)

    plan_title = Column(String(200), nullable=False)
    total_days = Column(Integer, nullable=False)
    servings = Column(Integer, nullable=False)

    dietary_preferences = Column(JSON, nullable=False, default=list)
    cuisine = Column(String(100), nullable=True)

    # Stores the complete structured daily meal plan.
    days = Column(JSON, nullable=False)

    summary = Column(Text, nullable=True)
    model_used = Column(String(100), nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
