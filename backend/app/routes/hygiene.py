
"""API routes for Restaurant Hygiene Detection."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.history import AnalysisHistory
from app.schemas.hygiene import HygieneAnalysisResponse
from app.services.hygiene import HygieneService
from app.services.ollama_service import OllamaAPIError
from app.services.image_utils import ImageValidationError
from app.services.video_utils import VideoValidationError

router = APIRouter(prefix="/api/hygiene", tags=["Restaurant Hygiene"])

hygiene_service = HygieneService()


@router.post("/analyze-image", response_model=HygieneAnalysisResponse)
async def analyze_hygiene_image(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Analyze restaurant hygiene from an uploaded image."""

    try:
        return await hygiene_service.analyze_image(
            file=file,
            db=db,
        )

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc

    except ImageValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.post("/analyze-video", response_model=HygieneAnalysisResponse)
async def analyze_hygiene_video(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Analyze restaurant hygiene from an uploaded video."""

    try:
        return await hygiene_service.analyze_video(
            file=file,
            db=db,
        )

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc

    except VideoValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.get("/recent")
async def get_recent_hygiene_analyses(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve recent restaurant hygiene analyses."""

    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100.",
        )

    result = await db.execute(
        select(AnalysisHistory)
        .where(AnalysisHistory.module == "hygiene")
        .order_by(AnalysisHistory.created_at.desc())
        .limit(limit)
    )

    records = result.scalars().all()

    return [
        {
            "analysis_id": record.id,
            "module": record.module,
            "input_type": record.input_type,
            "filename": record.filename,
            "summary": record.summary,
            "created_at": record.created_at,
        }
        for record in records
    ]


@router.get("/{analysis_id}", response_model=HygieneAnalysisResponse)
async def get_hygiene_analysis(
    analysis_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a previously stored hygiene report."""

    result = await db.execute(
        select(AnalysisHistory).where(
            AnalysisHistory.id == analysis_id,
            AnalysisHistory.module == "hygiene",
        )
    )

    record = result.scalar_one_or_none()

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Hygiene analysis not found.",
        )

    try:
        return HygieneAnalysisResponse.model_validate_json(
            record.result_json
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=500,
            detail="Stored hygiene analysis could not be read.",
        ) from exc
