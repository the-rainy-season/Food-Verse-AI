
"""API routes for Module 2: Nutrition Estimation and Health Scoring."""

import json

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.history import AnalysisHistory
from app.schemas.nutrition import (
    NutritionAnalysisResponse,
    NutritionEstimateRequest,
    NutrientBreakdown,
    HealthScoreReport,
)
from app.services.nutrition import (
    NutritionAPIError,
    NutritionNotFoundError,
    NutritionService,
)

router = APIRouter(prefix="/api/nutrition", tags=["Nutrition"])


def get_nutrition_service() -> NutritionService:
    """Provide a nutrition service instance."""
    return NutritionService()


@router.post("/estimate", response_model=NutritionAnalysisResponse)
async def estimate_nutrition(
    request: NutritionEstimateRequest,
    db: AsyncSession = Depends(get_db),
    service: NutritionService = Depends(get_nutrition_service),
) -> NutritionAnalysisResponse:
    """Estimate nutrition for one or more user-specified food items."""

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            results = [
                await service.estimate_item(item, client)
                for item in request.items
            ]

    except NutritionAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    items_with_data = sum(
        item.nutrients is not None for item in results
    )
    items_missing_data = len(results) - items_with_data

    needs_confirmation = any(
        item.needs_portion_confirmation for item in results
    )

    is_complete = (
        items_missing_data == 0
        and not needs_confirmation
    )

    available_nutrients = [
        item.nutrients
        for item in results
        if item.nutrients is not None
    ]

    total_nutrients = None
    health_score = HealthScoreReport(
        score=None,
        base_score=70,
        rating_label="Unavailable",
        explanation=(
            "A health score cannot be calculated because no usable "
            "nutrition data and confirmed portions are available."
        ),
        criteria_breakdown=[],
        recommendations=[
            "Provide a confirmed serving size and usable nutrition data."
        ],
    )

    
    if available_nutrients:
        nutrient_fields = (
            "calories_kcal",
            "protein_g",
            "carbohydrates_g",
            "fat_g",
            "fiber_g",
            "sugar_g",
            "sodium_mg",
            "saturated_fat_g",
        )

        totals = {}

        for field in nutrient_fields:
            known_values = [
                getattr(item, field)
                for item in available_nutrients
                if getattr(item, field) is not None
            ]

            totals[field] = (
                round(sum(known_values), 2)
                if known_values
                else None
            )

        total_nutrients = NutrientBreakdown(**totals)


        health_score = service.calculate_health_score(total_nutrients)

    meal_title = request.meal_title or ", ".join(
        item.name for item in request.items[:3]
    )

    warnings = []

    if needs_confirmation:
        warnings.append(
            "Some serving sizes are missing. Confirm portion weights "
            "before relying on the nutrition totals."
        )

    if items_missing_data:
        warnings.append(
            f"Nutrition data is unavailable for {items_missing_data} "
            "food item(s)."
        )

    if any(
        item.source_status == "crowdsourced_fallback"
        for item in results
    ):
        warnings.append(
            "Some values come from crowdsourced Open Food Facts records."
        )

    response = NutritionAnalysisResponse(
        meal_title=meal_title,
        is_estimate=True,
        is_complete=is_complete,
        needs_portion_confirmation=needs_confirmation,
        items_with_data=items_with_data,
        items_missing_data=items_missing_data,
        total_nutrients=total_nutrients,
        items=results,
        health_score=health_score,
        summary=(
            f"Nutrition information found for {items_with_data} of "
            f"{len(results)} food item(s)."
        ),
        warnings=warnings,
        disclaimer=(
            "Values are database-based estimates scaled to the "
            "provided serving sizes. Actual nutrition varies with "
            "ingredients, brands, recipes and preparation. The health "
            "score is an educational heuristic, not medical advice."
        ),
    )

    history = AnalysisHistory(
        module="nutrition",
        title=meal_title,
        input_type="text",
        filename=None,
        summary=response.summary,
        result_json=response.model_dump_json(),
    )

    db.add(history)
    await db.commit()
    await db.refresh(history)

    response.analysis_id = history.id
    return response


@router.get("/recent")
async def list_recent_nutrition(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Return recent nutrition analyses."""

    from sqlalchemy import desc, select

    statement = (
        select(AnalysisHistory)
        .where(AnalysisHistory.module == "nutrition")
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
