
"""API routes for food temperature monitoring."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.temperature import TemperatureRecord
from app.schemas.temperature import (
    TemperatureRecordCreate,
    TemperatureRecordResponse,
)
from app.services.temperature import (
    TEMPERATURE_RULES,
    evaluate_temperature,
)


router = APIRouter(
    prefix="/api/temperature",
    tags=["Temperature Monitoring"],
)


@router.post(
    "/records",
    response_model=TemperatureRecordResponse,
    status_code=201,
)
async def create_temperature_record(
    payload: TemperatureRecordCreate,
    db: AsyncSession = Depends(get_db),
) -> TemperatureRecordResponse:
    """Create and evaluate a manual temperature record."""

    if payload.category not in TEMPERATURE_RULES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported temperature monitoring category.",
        )

    status, description = evaluate_temperature(
        payload.category,
        payload.temperature_c,
    )

    record = TemperatureRecord(
        food_name=payload.food_name.strip(),
        category=payload.category,
        temperature_c=payload.temperature_c,
        status=status,
        threshold_description=description,
        location=payload.location,
        notes=payload.notes,
    )

    db.add(record)
    await db.commit()
    await db.refresh(record)

    return record


@router.get(
    "/records",
    response_model=list[TemperatureRecordResponse],
)
async def list_temperature_records(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[TemperatureRecord]:
    """Return the most recent temperature records."""

    statement = (
        select(TemperatureRecord)
        .order_by(
            desc(TemperatureRecord.recorded_at),
            desc(TemperatureRecord.id),
        )
        .limit(limit)
    )

    result = await db.execute(statement)
    return list(result.scalars().all())
