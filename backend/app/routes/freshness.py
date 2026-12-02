
"""API routes for Module 3: Food Freshness Assessment."""

import json

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.history import AnalysisHistory
from app.schemas.freshness import FreshnessAnalysisResponse
from app.services.freshness import FreshnessService
from app.services.ollama_service import OllamaAPIError
from app.services.image_utils import ImageValidationError


router = APIRouter(
    prefix="/api/freshness",
    tags=["Freshness Assessment"],
)


def get_freshness_service() -> FreshnessService:
    """Provide a freshness service instance."""
    return FreshnessService()


@router.post("/analyze", response_model=FreshnessAnalysisResponse)
async def analyze_freshness(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    service: FreshnessService = Depends(get_freshness_service),
) -> FreshnessAnalysisResponse:
    """Assess visible freshness indicators using Ollama Vision."""

    try:
        return await service.analyze_image(file=file, db=db)

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc

    except ImageValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc


@router.get("/recent")
async def list_recent_freshness(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Return recent freshness assessments."""

    statement = (
        select(AnalysisHistory)
        .where(AnalysisHistory.module == "freshness")
        .order_by(
            desc(AnalysisHistory.created_at),
            desc(AnalysisHistory.id),
        )
        .limit(max(1, min(limit, 50)))
    )

    result = await db.execute(statement)
    records = result.scalars().all()

    return [
        {
            "id": record.id,
            "title": record.title,
            "summary": record.summary,
            "created_at": record.created_at.isoformat(),
            "result": json.loads(record.result_json),
        }
        for record in records
    ]
