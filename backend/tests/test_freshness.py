
"""Tests for Module 3: Food Freshness Assessment."""

import asyncio
from collections.abc import AsyncGenerator
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings
from app.core.database import Base, get_db
from app.main import app
from app.routes.freshness import get_freshness_service
from app.schemas.freshness import GeminiFreshnessOutput
from app.services.freshness import FreshnessService
from app.services.ollama_service import OllamaAPIError, OllamaService


def _make_image_bytes() -> bytes:
    """Create a valid test food image."""
    buffer = BytesIO()
    image = Image.new("RGB", (200, 150), color=(220, 120, 40))
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def isolated_db(tmp_path: Path):
    """Create an isolated temporary database for each test."""

    db_file = tmp_path / "test_freshness.db"

    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file.as_posix()}",
        future=True,
    )

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def init_test_db() -> None:
        from app.models import history  # noqa: F401

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    asyncio.run(init_test_db())

    app.dependency_overrides[get_db] = override_get_db

    yield

    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def _mock_service(
    output: GeminiFreshnessOutput,
) -> tuple[FreshnessService, MagicMock]:
    """Create a freshness service with mocked Ollama output."""

    settings = Settings(
        ollama_base_url="http://localhost:11434",
        ollama_vision_model="qwen2.5vl:3b",
    )

    mock_ollama = MagicMock(spec=OllamaService)

    mock_ollama.generate_structured_from_image = AsyncMock(
        return_value=output
    )

    service = FreshnessService(
        ollama_service=mock_ollama,
        settings=settings,
    )

    return service, mock_ollama


def test_fresh_food_assessment_success_and_history(isolated_db):
    """A fresh-looking food image should be assessed and saved."""

    output = GeminiFreshnessOutput(
        is_food_image=True,
        food_name="Fresh Apple",
        freshness_status="appears_fresh",
        confidence=0.94,
        visible_indicators=[
            "Natural red color",
            "Smooth visible skin",
        ],
        explanation="The apple appears visually fresh.",
        safety_recommendations=[
            "Wash before eating.",
        ],
        warnings=[],
    )

    service, mock_ollama = _mock_service(output)

    app.dependency_overrides[get_freshness_service] = lambda: service

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "apple.png",
                    _make_image_bytes(),
                    "image/png",
                )
            },
        )

        recent_response = client.get("/api/freshness/recent")

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_id"] is not None
    assert data["is_food_image"] is True
    assert data["food_name"] == "Fresh Apple"
    assert data["freshness_status"] == "appears_fresh"
    assert data["confidence"] == 0.94
    assert len(data["visible_indicators"]) == 2
    assert data["model_used"] == "qwen2.5vl:3b"
    assert "not a food safety test" in data["disclaimer"].lower()

    mock_ollama.generate_structured_from_image.assert_awaited_once()

    assert recent_response.status_code == 200

    recent = recent_response.json()

    assert len(recent) == 1
    assert recent[0]["title"] == "Fresh Apple"


def test_visible_spoilage_indicators_are_reported(isolated_db):
    """Visible spoilage indicators should be returned with warnings."""

    output = GeminiFreshnessOutput(
        is_food_image=True,
        food_name="Strawberries",
        freshness_status="visible_spoilage_indicators",
        confidence=0.91,
        visible_indicators=[
            "Mold-like white patches",
            "Darkened areas",
        ],
        explanation="Visible changes may indicate deterioration.",
        safety_recommendations=[
            "Do not rely on appearance alone.",
            "Discard food when spoilage is suspected.",
        ],
        warnings=[
            "Visual assessment cannot confirm microbial safety."
        ],
    )

    service, _ = _mock_service(output)

    app.dependency_overrides[get_freshness_service] = lambda: service

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "strawberries.png",
                    _make_image_bytes(),
                    "image/png",
                )
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["freshness_status"] == "visible_spoilage_indicators"
    assert "Mold-like white patches" in data["visible_indicators"]
    assert len(data["safety_recommendations"]) == 2
    assert len(data["warnings"]) >= 1


def test_non_food_image_returns_inconclusive(isolated_db):
    """A non-food image should not receive a food freshness classification."""

    output = GeminiFreshnessOutput(
        is_food_image=False,
        food_name="Unknown",
        freshness_status="inconclusive",
        confidence=0.95,
        visible_indicators=[],
        explanation="The image does not appear to contain food.",
        safety_recommendations=[],
        warnings=[],
    )

    service, _ = _mock_service(output)

    app.dependency_overrides[get_freshness_service] = lambda: service

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "desk.png",
                    _make_image_bytes(),
                    "image/png",
                )
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["is_food_image"] is False
    assert data["freshness_status"] == "inconclusive"
    assert data["food_name"] == "Unknown"
    assert len(data["safety_recommendations"]) >= 1
    assert len(data["warnings"]) >= 1


def test_inconclusive_freshness_assessment(isolated_db):
    """Unclear visual evidence should produce an inconclusive result."""

    output = GeminiFreshnessOutput(
        is_food_image=True,
        food_name="Cooked Rice",
        freshness_status="inconclusive",
        confidence=0.45,
        visible_indicators=[],
        explanation="The image does not provide enough visual evidence.",
        safety_recommendations=[
            "Check storage time and temperature.",
        ],
        warnings=[
            "Appearance cannot establish food safety."
        ],
    )

    service, _ = _mock_service(output)

    app.dependency_overrides[get_freshness_service] = lambda: service

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "rice.png",
                    _make_image_bytes(),
                    "image/png",
                )
            },
        )

    assert response.status_code == 200
    assert response.json()["freshness_status"] == "inconclusive"


def test_invalid_image_returns_400(isolated_db):
    """Corrupted image data should be rejected."""

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "broken.png",
                    b"not-a-valid-image",
                    "image/png",
                )
            },
        )

    assert response.status_code == 400


def test_ollama_connection_error_returns_503(isolated_db):
    """Ollama connection failures should return HTTP 503."""

    settings = Settings(
        ollama_vision_model="qwen2.5vl:3b"
    )

    mock_ollama = MagicMock(spec=OllamaService)

    mock_ollama.generate_structured_from_image = AsyncMock(
        side_effect=OllamaAPIError(
            "Cannot connect to Ollama. Make sure the Ollama application is running.",
            status_code=503,
        )
    )

    service = FreshnessService(
        ollama_service=mock_ollama,
        settings=settings,
    )

    app.dependency_overrides[get_freshness_service] = lambda: service

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "apple.png",
                    _make_image_bytes(),
                    "image/png",
                )
            },
        )

    assert response.status_code == 503
    assert "ollama" in response.json()["detail"].lower()


def test_ollama_inference_error_returns_502(isolated_db):
    """Ollama inference failures should return HTTP 502."""

    settings = Settings(
        ollama_vision_model="qwen2.5vl:3b"
    )

    mock_ollama = MagicMock(spec=OllamaService)

    mock_ollama.generate_structured_from_image = AsyncMock(
        side_effect=OllamaAPIError(
            "Ollama returned HTTP 500: Internal server error",
            status_code=502,
        )
    )

    service = FreshnessService(
        ollama_service=mock_ollama,
        settings=settings,
    )

    app.dependency_overrides[get_freshness_service] = lambda: service

    with TestClient(app) as client:
        response = client.post(
            "/api/freshness/analyze",
            files={
                "file": (
                    "apple.png",
                    _make_image_bytes(),
                    "image/png",
                )
            },
        )

    assert response.status_code == 502
    assert "ollama" in response.json()["detail"].lower()
