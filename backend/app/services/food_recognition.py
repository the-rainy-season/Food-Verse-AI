
"""Module 1 service: Food Recognition and Classification."""

from typing import Literal

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.models.history import AnalysisHistory
from app.schemas.food_recognition import (
    DetectedFoodItem,
    FoodRecognitionResponse,
    GeminiFoodRecognitionOutput,
    ImageMetadata,
    ImageFeatureSummary,
)
from app.services.ollama_service import OllamaService
from app.services.image_utils import validate_and_prepare_image
from app.services.image_features import extract_image_features


FOOD_RECOGNITION_SYSTEM_INSTRUCTION = (
    "You are an expert culinary computer-vision assistant for Food Verse AI. "
    "Analyze uploaded images accurately and conservatively. Never invent food items "
    "that are not visibly present. If the image does not contain food or beverages, "
    "set is_food_image to false, dish_name to 'Non-food image', and detected_items to []. "
    "Return valid structured data matching the requested schema."
)

FOOD_RECOGNITION_DISCLAIMER = (
    "Food identification, portion descriptions, and confidence scores are AI-generated visual "
    "estimates and may not detect hidden ingredients or exact preparation details."
)


def _confidence_band(score: float) -> Literal["high", "medium", "low"]:
    """Map numeric confidence score to a consistent human-readable label."""
    if score >= 0.8:
        return "high"
    if score >= 0.5:
        return "medium"
    return "low"


def _build_recognition_prompt(user_notes: str | None) -> str:
    """Build the vision prompt with optional user context."""
    base_prompt = (
        "Inspect the uploaded image and identify the primary dish as well as every distinct "
        "visible food item, side dish, garnish, or beverage. For each detected item, provide: "
        "name, category (main_dish, side_dish, fruit, vegetable, beverage, dessert, condiment, snack, or other), "
        "confidence (0.0 to 1.0), confidence_label ('high', 'medium', or 'low'), "
        "estimated_portion (brief visual estimate), and visual_cues (visible traits like texture, color, plating). "
        "Also list high-level dietary_observations and any image quality or occlusion warnings."
    )

    if user_notes and user_notes.strip():
        return f"{base_prompt}\n\nAdditional user context: {user_notes.strip()}"

    return base_prompt


class FoodRecognitionService:
    """Coordinates image validation, Ollama vision classification, and history logging."""

    def __init__(
        self,
        ollama_service: OllamaService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.ollama_service = ollama_service or OllamaService(
            settings=self.settings
        )

    async def analyze_image(
        self,
        *,
        file: UploadFile,
        notes: str | None = None,
        db: AsyncSession | None = None,
    ) -> FoodRecognitionResponse:
        """Validate an uploaded image, extract features, classify food, and save history."""

        # 1. Validate and preprocess the uploaded image.
        prepared = await validate_and_prepare_image(
            file=file,
            max_size_mb=self.settings.max_image_size_mb,
        )

        # 2. Extract visual features from the prepared image.
        features = extract_image_features(prepared.data)

        # 3. Analyze the image using the local Ollama vision model.
        ai_output = await self.ollama_service.generate_structured_from_image(
            image_bytes=prepared.data,
            mime_type=prepared.mime_type,
            prompt=_build_recognition_prompt(notes),
            response_schema=GeminiFoodRecognitionOutput,
            system_instruction=FOOD_RECOGNITION_SYSTEM_INSTRUCTION,
        )

        # 4. Normalize detected food items.
        normalized_items = [
            DetectedFoodItem(
                name=item.name,
                category=item.category,
                confidence=round(float(item.confidence), 3),
                confidence_label=_confidence_band(float(item.confidence)),
                estimated_portion=item.estimated_portion,
                visual_cues=item.visual_cues,
            )
            for item in ai_output.detected_items
        ]

        # 5. Prepare warnings.
        warnings = list(ai_output.warnings)

        if not ai_output.is_food_image and not warnings:
            warnings.append(
                "No recognizable food or beverage was detected in this image. "
                "Please upload a clearer food photo."
            )

        # 6. Prepare image metadata.
        image_metadata = ImageMetadata(
            filename=prepared.filename,
            original_format=prepared.original_format,
            width=prepared.width,
            height=prepared.height,
            size_bytes=prepared.size_bytes,
        )

        # 7. Build the final response, including extracted image features.
        response = FoodRecognitionResponse(
            analysis_id=None,
            is_food_image=ai_output.is_food_image,
            dish_name=ai_output.dish_name,
            cuisine_or_style=ai_output.cuisine_or_style,
            summary=ai_output.summary,
            detected_items=normalized_items,
            dietary_observations=ai_output.dietary_observations,
            warnings=warnings,
            image_metadata=image_metadata,
            image_features=ImageFeatureSummary(**features),
            model_used=self.settings.ollama_vision_model,
            disclaimer=FOOD_RECOGNITION_DISCLAIMER,
        )

        # 8. Save analysis history when a database session is available.
        if db is not None:
            record = AnalysisHistory(
                module="food_recognition",
                title=response.dish_name,
                input_type="image",
                filename=prepared.filename,
                summary=response.summary,
                result_json=response.model_dump_json(),
            )

            db.add(record)
            await db.commit()
            await db.refresh(record)

            response.analysis_id = record.id

        return response
