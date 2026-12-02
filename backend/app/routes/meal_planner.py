
"""API routes for AI-powered meal planning."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.meal_planner import (
    MealPlanRequest,
    MealPlanResponse,
)
from app.services.meal_planner import MealPlannerService
from app.services.meal_plan_storage import meal_plan_storage
from app.services.ollama_service import OllamaAPIError


router = APIRouter(
    prefix="/api/meal-planner",
    tags=["Meal Planner"],
)


def get_meal_planner_service() -> MealPlannerService:
    """Provide a meal planner service instance."""
    return MealPlannerService()


def serialize_meal_plan(plan) -> MealPlanResponse:
    """Convert a saved database record into an API response."""

    return MealPlanResponse(
        plan_title=plan.plan_title,
        total_days=plan.total_days,
        servings=plan.servings,
        dietary_preferences=plan.dietary_preferences or [],
        cuisine=plan.cuisine,
        days=plan.days or [],
        summary=plan.summary,
        model_used=plan.model_used,
        analysis_id=plan.id,
        disclaimer=(
            "Meal suggestions are AI-generated. Adjust ingredients "
            "and portions to your nutritional needs, allergies, "
            "and dietary requirements."
        ),
    )


@router.post(
    "/generate",
    response_model=MealPlanResponse,
)
async def generate_meal_plan(
    request: MealPlanRequest,
    db: AsyncSession = Depends(get_db),
    service: MealPlannerService = Depends(get_meal_planner_service),
) -> MealPlanResponse:
    """Generate and save a meal plan."""

    try:
        meal_plan = await service.generate_meal_plan(request)

        saved_plan = await meal_plan_storage.save_meal_plan(
            db,
            meal_plan,
        )

        return meal_plan.model_copy(
            update={"analysis_id": saved_plan.id}
        )

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc


@router.get(
    "/",
    response_model=list[MealPlanResponse],
)
async def get_meal_plans(
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[MealPlanResponse]:
    """Retrieve recently saved meal plans."""

    plans = await meal_plan_storage.get_meal_plans(
        db,
        limit,
    )

    return [
        serialize_meal_plan(plan)
        for plan in plans
    ]


@router.get(
    "/{plan_id}",
    response_model=MealPlanResponse,
)
async def get_meal_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
) -> MealPlanResponse:
    """Retrieve a saved meal plan by ID."""

    plan = await meal_plan_storage.get_meal_plan_by_id(
        db,
        plan_id,
    )

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail="Meal plan not found.",
        )

    return serialize_meal_plan(plan)


@router.delete("/{plan_id}")
async def delete_meal_plan(
    plan_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a saved meal plan."""

    deleted = await meal_plan_storage.delete_meal_plan(
        db,
        plan_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Meal plan not found.",
        )

    return {
        "message": "Meal plan deleted successfully.",
        "id": plan_id,
    }
