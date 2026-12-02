"""Health and configuration status routes."""

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/health")
async def health_check() -> dict:
    """Return service health and non-sensitive integration readiness flags."""
    settings = get_settings()
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "version": settings.app_version,
        "gemini_configured": settings.is_gemini_configured,
        "usda_configured": settings.is_usda_configured,
        "gemini_model": settings.gemini_model,
    }
