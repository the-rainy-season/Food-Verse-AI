
"""API routes for Module 1: Food Recognition and Classification."""

import json

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.history import AnalysisHistory
from app.schemas.food_recognition import FoodRecognitionResponse
from app.services.food_recognition import FoodRecognitionService
from app.services.ollama_service import OllamaAPIError
from app.services.image_utils import ImageValidationError

router = APIRouter(prefix="/api/food-recognition", tags=["Food Recognition"])


def get_food_recognition_service() -> FoodRecognitionService:
    """Provide a FoodRecognitionService instance for route injection."""
    return FoodRecognitionService()


@router.post("/analyze", response_model=FoodRecognitionResponse)
async def analyze_food_image(
    file: UploadFile = File(
        ...,
        description="Food image file (JPEG, PNG, WEBP, BMP, or GIF).",
    ),
    notes: str | None = Form(
        default=None,
        description="Optional user notes about the dish.",
    ),
    db: AsyncSession = Depends(get_db),
    service: FoodRecognitionService = Depends(get_food_recognition_service),
) -> FoodRecognitionResponse:
    """Upload a food image and identify dishes using Ollama Vision."""

    try:
        return await service.analyze_image(file=file, notes=notes, db=db)

    except ImageValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc


@router.get("/recent")
async def list_recent_recognitions(
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Return recent persisted food recognition results from SQLite."""

    stmt = (
        select(AnalysisHistory)
        .where(AnalysisHistory.module == "food_recognition")
        .order_by(desc(AnalysisHistory.created_at), desc(AnalysisHistory.id))
        .limit(limit)
    )

    result = await db.execute(stmt)
    records = result.scalars().all()

    return [
        {
            "id": record.id,
            "title": record.title,
            "filename": record.filename,
            "summary": record.summary,
            "created_at": record.created_at.isoformat(),
            "result": json.loads(record.result_json),
        }
        for record in records
    ]
