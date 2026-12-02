"""FastAPI application entrypoint for Food Verse AI."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.routes.food_recognition import router as food_recognition_router
from app.routes.health import router as health_router
from app.routes.nutrition import router as nutrition_router
from app.routes.freshness import router as freshness_router
from app.routes.hygiene import router as hygiene_router
from app.routes.recipes import router as recipes_router
from app.routes.temperature import router as temperature_router
from app.routes.inventory import router as inventory_router
from app.routes.meal_planner import router as meal_planner_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables on application startup."""
    await init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Multimodal AI-Powered Food Intelligence Platform Backend API",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(food_recognition_router)
    application.include_router(nutrition_router)
    application.include_router(freshness_router)
    application.include_router(hygiene_router)
    application.include_router(recipes_router)
    application.include_router(temperature_router)
    application.include_router(inventory_router)
    application.include_router(meal_planner_router)

    @application.get("/", tags=["System"])
    async def root() -> dict[str, str]:
        return {
            "message": f"{settings.app_name} API is running.",
            "docs": "/docs",
            "health": "/api/health",
        }

    return application


app = create_app()
