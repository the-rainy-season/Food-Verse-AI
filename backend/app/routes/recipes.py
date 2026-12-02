"""API routes for Smart Kitchen recipe generation."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.recipes import (
    RecipeGenerationRequest,
    RecipeGenerationResponse,
)
from app.services.ollama_service import OllamaAPIError
from app.services.recipes import RecipeService
from fastapi import APIRouter, Depends, HTTPException, Query


router = APIRouter(
    prefix="/api/recipes",
    tags=["Smart Kitchen"],
)


def get_recipe_service() -> RecipeService:
    """Provide a recipe service instance."""
    return RecipeService()


@router.post(
    "/generate",
    response_model=RecipeGenerationResponse,
)
async def generate_recipe(
    request: RecipeGenerationRequest,
    db: AsyncSession = Depends(get_db),
    service: RecipeService = Depends(get_recipe_service),
) -> RecipeGenerationResponse:
    """Generate a recipe from user-provided ingredients."""

    try:
        return await service.generate_recipe(request, db)

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc
@router.get(
    "/recommendations",
    response_model=RecipeGenerationResponse,
)
async def recommend_inventory_recipe(
    days: int = Query(default=7, ge=0, le=365),
    db: AsyncSession = Depends(get_db),
    service: RecipeService = Depends(get_recipe_service),
) -> RecipeGenerationResponse:
    """Generate a recipe using inventory items approaching expiry."""

    try:
        return await service.generate_inventory_recipe(db, days)

    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except OllamaAPIError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.message,
        ) from exc