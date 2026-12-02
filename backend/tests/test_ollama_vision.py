
import asyncio
from pathlib import Path

from pydantic import BaseModel, Field
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.ollama_service import OllamaService


class FoodTestResponse(BaseModel):
    is_food_image: bool
    food_name: str
    visible_description: str
    confidence: float = Field(ge=0, le=1)


async def main():
    image_path = Path("C:\\Users\\DELL\\OneDrive\\Documents\\Food-Verse-AI\\Fresh Tomatoes.jpg")

    if not image_path.exists():
        print("Image not found:", image_path.resolve())
        return

    image_bytes = image_path.read_bytes()

    service = OllamaService()

    print("Sending image to Ollama...")
    print("Model: qwen2.5vl:3b")

    result = await service.generate_structured_from_image(
        image_bytes=image_bytes,
        mime_type="image/jpeg",
        prompt=(
            "Identify the food in this image. "
            "Describe only visible characteristics. "
            "Return the requested structured information."
        ),
        response_schema=FoodTestResponse,
        system_instruction=(
            "You are a food image recognition assistant. "
            "Do not invent details."
        ),
    )

    print("\nAnalysis successful!")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
