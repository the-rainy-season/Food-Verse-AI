
"""Module 3 service: Food Freshness Classification."""

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.models.history import AnalysisHistory
from app.schemas.freshness import (
    FreshnessAnalysisResponse,
    GeminiFreshnessOutput,
)
from app.schemas.food_recognition import ImageMetadata
from app.services.ollama_service import OllamaService
from app.services.image_utils import validate_and_prepare_image


FRESHNESS_SYSTEM_INSTRUCTION = (
    "You are a cautious food-quality visual assessment assistant for Food Verse AI. "
    "Analyze only visible evidence in the uploaded image. "
    "Do not claim that food is safe to eat based on appearance alone. "
    "Do not invent mold, discoloration, or spoilage indicators. "
    "Distinguish visible observations from uncertainty. "
    "Do not infer whether food is organic, locally sourced, or chemically treated. "
    "Do not invent storage conditions, smell, taste, or hidden ingredients. "
    "If the image does not contain food, set is_food_image to false, "
    "food_name to 'Unknown', freshness_status to 'inconclusive', "
    "and leave visible_indicators empty. "
    "Return valid structured data matching the requested schema."
)


FRESHNESS_PROMPT = """
Assess the visible freshness condition of the food in this image.

Look for visible signs such as:
- Discoloration or unusual color changes
- Mold-like growth or unusual spots
- Wilting or shriveling
- Visible drying, bruising, or texture changes
- Unusual liquid or surface changes

Select exactly one freshness_status:
- appears_fresh
- possible_deterioration
- visible_spoilage_indicators
- inconclusive

Rules:
1. Assess only evidence directly visible in the image.
2. Explain which visible features support your assessment.
3. Never infer harvesting date, storage history, organic status,
   origin, or food safety from appearance.
4. Do not assume normal-looking food is microbiologically safe.
5. Do not identify invisible bacteria, toxins, or smells.
6. If the image is unclear or evidence is insufficient,
   use inconclusive.
7. Provide at least one practical, relevant safety recommendation.
8. Recommendations must be cautious and must not claim
   that the food is safe to eat.
9. If this is not a food image, set is_food_image to false,
   food_name to 'Unknown', freshness_status to 'inconclusive',
   and leave visible_indicators empty.
10. Do not invent mold, discoloration, or spoilage indicators.
11. Do not treat intact leaves, glossy surfaces, or bright colors
    alone as proof of freshness. Describe them only as visible
    characteristics.
"""



FRESHNESS_DISCLAIMER = (
    "This is an AI-generated visual assessment, not a food safety test. "
    "Food may contain harmful microorganisms or toxins without visible signs. "
    "Never rely on appearance alone to determine whether food is safe to eat."
)


class FreshnessService:
    """Coordinates image validation, Ollama freshness assessment, and history."""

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
        db: AsyncSession | None = None,
    ) -> FreshnessAnalysisResponse:
        """Analyze visible freshness indicators in an uploaded food image."""

        # 1. Validate and preprocess the image.
        prepared = await validate_and_prepare_image(
            file=file,
            max_size_mb=self.settings.max_image_size_mb,
        )

        # 2. Ask Ollama Vision for structured freshness assessment.
        ai_output = await self.ollama_service.generate_structured_from_image(
            image_bytes=prepared.data,
            mime_type=prepared.mime_type,
            prompt=FRESHNESS_PROMPT,
            response_schema=GeminiFreshnessOutput,
            system_instruction=FRESHNESS_SYSTEM_INSTRUCTION,
        )

        # 3. Prepare image metadata.
        image_metadata = ImageMetadata(
            filename=prepared.filename,
            original_format=prepared.original_format,
            width=prepared.width,
            height=prepared.height,
            size_bytes=prepared.size_bytes,
        )

        warnings = list(ai_output.warnings)

        if not ai_output.is_food_image:
            warnings.append(
                "The uploaded image does not appear to contain recognizable food."
            )

            recommendations = [
                "Upload a clear image of the food you want to assess."
            ]

        else:
            recommendations = list(ai_output.safety_recommendations)
            if not recommendations:
                recommendations = [
            "Wash tomatoes thoroughly under clean running water before consumption.",
            "Remove damaged or moldy portions and discard food showing signs of spoilage.",
            "Refrigerate cut tomatoes promptly."
        ]

        # 4. Build response.
        response = FreshnessAnalysisResponse(
            analysis_id=None,
            is_food_image=ai_output.is_food_image,
            food_name=ai_output.food_name,
            freshness_status=ai_output.freshness_status,
            confidence=round(float(ai_output.confidence), 3),
            visible_indicators=ai_output.visible_indicators,
            explanation=ai_output.explanation,
            safety_recommendations=recommendations,
            warnings=warnings,
            image_metadata=image_metadata,
            model_used=self.settings.ollama_vision_model,
            disclaimer=FRESHNESS_DISCLAIMER,
        )

        # 5. Persist analysis history.
        if db is not None:
            record = AnalysisHistory(
                module="freshness",
                title=response.food_name,
                input_type="image",
                filename=prepared.filename,
                summary=response.explanation,
                result_json=response.model_dump_json(),
            )

            db.add(record)
            await db.commit()
            await db.refresh(record)

            response.analysis_id = record.id

        return response
