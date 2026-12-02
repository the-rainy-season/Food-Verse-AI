
"""Tests for Module 1: Food Recognition and Classification."""

import asyncio
from collections.abc import AsyncGenerator
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.core.database import Base, get_db
from app.main import app
from app.routes.food_recognition import get_food_recognition_service
from app.schemas.food_recognition import (
    DetectedFoodItem,
    GeminiFoodRecognitionOutput,
)
from app.services.food_recognition import FoodRecognitionService
from app.services.ollama_service import OllamaAPIError, OllamaService


def _make_image_bytes(
    fmt: str = "PNG",
    size: tuple[int, int] = (120, 90),
    color: tuple[int, int, int] = (220, 120, 40),
) -> bytes:
    """Create a valid in-memory image for upload testing."""
    buf = BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
def isolated_db(tmp_path: Path):
    """Provide an isolated temporary SQLite database session override per test."""

    db_file = tmp_path / "test_food_verse.db"

    test_engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file.as_posix()}",
        future=True,
    )

    test_session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def _init_test_db() -> None:
        from app.models import history  # noqa: F401

        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with test_session_factory() as session:
            yield session

    asyncio.run(_init_test_db())
    app.dependency_overrides[get_db] = _override_get_db

    yield

    app.dependency_overrides.clear()
    asyncio.run(test_engine.dispose())


def _mock_ollama_service(
    output: GeminiFoodRecognitionOutput | None = None,
) -> MagicMock:
    """Create a mocked Ollama service for route tests."""

    mock_ollama = MagicMock(spec=OllamaService)

    mock_ollama.generate_structured_from_image = AsyncMock(
        return_value=output
    )

    return mock_ollama


def test_health_endpoint(isolated_db) -> None:
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200

    payload = response.json()

    assert payload["status"] == "ok"
    assert payload["app_name"] == "Food Verse AI"
    assert "gemini_configured" in payload
    assert "gemini_api_key" not in payload


def test_analyze_valid_food_image_success_and_persists_history(isolated_db) -> None:

    mock_ai_output = GeminiFoodRecognitionOutput(
        is_food_image=True,
        dish_name="Masala Dosa with Chutney",
        cuisine_or_style="South Indian",
        summary="A crispy golden dosa served with coconut chutney and sambar.",
        detected_items=[
            DetectedFoodItem(
                name="Masala Dosa",
                category="main_dish",
                confidence=0.94,
                confidence_label="high",
                estimated_portion="1 dosa (~180g)",
                visual_cues=["golden-brown crepe", "folded edges"],
            ),
            DetectedFoodItem(
                name="Coconut Chutney",
                category="condiment",
                confidence=0.68,
                confidence_label="high",
                estimated_portion="2 tbsp",
                visual_cues=["white creamy dip"],
            ),
            DetectedFoodItem(
                name="Curry Leaf Garnish",
                category="other",
                confidence=0.42,
                confidence_label="medium",
                estimated_portion="few leaves",
                visual_cues=["small dark green leaf"],
            ),
        ],
        dietary_observations=["Vegetarian-appearing"],
        warnings=[],
    )

    test_settings = Settings(
        ollama_vision_model="qwen2.5vl:3b"
    )

    mock_ollama = _mock_ollama_service(mock_ai_output)

    app.dependency_overrides[get_food_recognition_service] = lambda: (
        FoodRecognitionService(
            ollama_service=mock_ollama,
            settings=test_settings,
        )
    )

    img_bytes = _make_image_bytes(fmt="PNG", size=(200, 150))

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={"file": ("dosa.png", img_bytes, "image/png")},
            data={"notes": "Breakfast plate"},
        )

        recent_response = client.get(
            "/api/food-recognition/recent?limit=5"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_id"] is not None
    assert data["is_food_image"] is True
    assert data["dish_name"] == "Masala Dosa with Chutney"

    assert data["detected_items"][0]["confidence_label"] == "high"
    assert data["detected_items"][1]["confidence_label"] == "medium"
    assert data["detected_items"][2]["confidence_label"] == "low"

    assert data["image_metadata"]["original_format"] == "PNG"
    assert data["image_metadata"]["width"] == 200
    assert data["image_metadata"]["height"] == 150

    assert data["model_used"] == "qwen2.5vl:3b"
    assert "estimate" in data["disclaimer"].lower()

    mock_ollama.generate_structured_from_image.assert_awaited_once()

    assert recent_response.status_code == 200

    recent = recent_response.json()

    assert len(recent) == 1
    assert recent[0]["title"] == "Masala Dosa with Chutney"


def test_analyze_non_food_image_returns_warning(isolated_db) -> None:

    mock_ai_output = GeminiFoodRecognitionOutput(
        is_food_image=False,
        dish_name="Non-food image",
        cuisine_or_style="Unknown",
        summary="The uploaded image appears to show a laptop desk setup rather than food.",
        detected_items=[],
        dietary_observations=[],
        warnings=[],
    )

    test_settings = Settings(
        ollama_vision_model="qwen2.5vl:3b"
    )

    mock_ollama = _mock_ollama_service(mock_ai_output)

    app.dependency_overrides[get_food_recognition_service] = lambda: (
        FoodRecognitionService(
            ollama_service=mock_ollama,
            settings=test_settings,
        )
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={
                "file": (
                    "desk.jpg",
                    _make_image_bytes(fmt="JPEG"),
                    "image/jpeg",
                )
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["is_food_image"] is False
    assert data["detected_items"] == []
    assert len(data["warnings"]) >= 1


def test_analyze_unsupported_file_format_returns_415(isolated_db) -> None:

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )

    assert response.status_code == 415
    assert "unsupported" in response.json()["detail"].lower()


def test_analyze_empty_file_returns_400(isolated_db) -> None:

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={"file": ("empty.png", b"", "image/png")},
        )

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_analyze_corrupt_image_bytes_returns_400(isolated_db) -> None:

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={
                "file": (
                    "fake.jpg",
                    b"not-actually-a-jpeg-file",
                    "image/jpeg",
                )
            },
        )

    assert response.status_code == 400
    assert "not a valid" in response.json()["detail"].lower()


def test_analyze_oversized_image_returns_413(isolated_db) -> None:

    test_settings = Settings(
        ollama_vision_model="qwen2.5vl:3b",
        max_image_size_mb=0,
    )

    mock_ollama = _mock_ollama_service()

    app.dependency_overrides[get_food_recognition_service] = lambda: (
        FoodRecognitionService(
            ollama_service=mock_ollama,
            settings=test_settings,
        )
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={
                "file": (
                    "big.png",
                    _make_image_bytes(fmt="PNG"),
                    "image/png",
                )
            },
        )

    assert response.status_code == 413
    assert "exceeds" in response.json()["detail"].lower()

    mock_ollama.generate_structured_from_image.assert_not_awaited()


def test_analyze_ollama_connection_error_returns_503(isolated_db) -> None:

    test_settings = Settings(
        ollama_vision_model="qwen2.5vl:3b"
    )

    mock_ollama = _mock_ollama_service()

    mock_ollama.generate_structured_from_image.side_effect = (
        OllamaAPIError(
            "Cannot connect to Ollama. Make sure the Ollama application is running.",
            503,
        )
    )

    app.dependency_overrides[get_food_recognition_service] = lambda: (
        FoodRecognitionService(
            ollama_service=mock_ollama,
            settings=test_settings,
        )
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={
                "file": (
                    "meal.png",
                    _make_image_bytes(fmt="PNG"),
                    "image/png",
                )
            },
        )

    assert response.status_code == 503
    assert "ollama" in response.json()["detail"].lower()


def test_analyze_ollama_inference_error_returns_502(isolated_db) -> None:

    test_settings = Settings(
        ollama_vision_model="qwen2.5vl:3b"
    )

    mock_ollama = _mock_ollama_service()

    mock_ollama.generate_structured_from_image.side_effect = (
        OllamaAPIError(
            "Ollama returned HTTP 500: Internal server error",
            502,
        )
    )

    app.dependency_overrides[get_food_recognition_service] = lambda: (
        FoodRecognitionService(
            ollama_service=mock_ollama,
            settings=test_settings,
        )
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/food-recognition/analyze",
            files={
                "file": (
                    "meal.png",
                    _make_image_bytes(fmt="PNG"),
                    "image/png",
                )
            },
        )

    assert response.status_code == 502
    assert "ollama" in response.json()["detail"].lower()
