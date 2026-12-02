
"""Local Ollama multimodal AI service for Food Verse AI."""

import base64
import json
import re
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class OllamaNotConfiguredError(Exception):
    """Raised when Ollama configuration is unavailable."""


class OllamaAPIError(Exception):
    """Raised when Ollama inference fails."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class OllamaService:
    """Communicate with locally running Ollama models."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.base_url = self.settings.ollama_base_url.rstrip("/")

    async def generate_structured_from_image(
        self,
        *,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
        response_schema: type[SchemaT],
        system_instruction: str | None = None,
    ) -> SchemaT:
        """Analyze an image and validate the returned structured response."""

        if not image_bytes:
            raise OllamaAPIError("The uploaded image is empty.", 400)

        model = self.settings.ollama_vision_model
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")

        messages = []

        if system_instruction:
            messages.append({
                "role": "system",
                "content": system_instruction,
            })

        messages.append({
            "role": "user",
            "content": prompt,
            "images": [image_base64],
        })

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "format": response_schema.model_json_schema(),
            "options": {
                "temperature": 0.2,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )

            if response.status_code == 404:
                raise OllamaAPIError(
                    f"Ollama model '{model}' was not found. "
                    f"Run: ollama pull {model}",
                    503,
                )

            if response.status_code >= 400:
                raise OllamaAPIError(
                    f"Ollama returned HTTP {response.status_code}: "
                    f"{response.text[:500]}",
                    502,
                )

            data = response.json()
            content = data.get("message", {}).get("content", "")

            if not content:
                raise OllamaAPIError(
                    "Ollama returned an empty response.",
                    502,
                )

            return self._parse_response(content, response_schema)

        except httpx.ConnectError as exc:
            raise OllamaAPIError(
                "Cannot connect to Ollama. Make sure the Ollama application "
                "is running on http://localhost:11434.",
                503,
            ) from exc

        except httpx.TimeoutException as exc:
            raise OllamaAPIError(
                "Ollama took too long to respond. Try again.",
                504,
            ) from exc

        except OllamaAPIError:
            raise

        except (ValueError, KeyError, TypeError) as exc:
            raise OllamaAPIError(
                f"Could not read Ollama's response: {exc}",
                502,
            ) from exc

        except httpx.HTTPError as exc:
            raise OllamaAPIError(
                f"Communication with Ollama failed: {exc}",
                502,
            ) from exc

    async def generate_structured_text(
        self,
        *,
        prompt: str,
        response_schema: type[SchemaT],
        system_instruction: str | None = None,
    ) -> SchemaT:
        """Generate and validate structured text using Ollama."""

        if not prompt.strip():
            raise OllamaAPIError("The prompt cannot be empty.", 400)

        model = self.settings.ollama_text_model

        messages = []

        if system_instruction:
            messages.append({
                "role": "system",
                "content": system_instruction,
            })

        messages.append({
            "role": "user",
            "content": prompt,
        })

        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "format": response_schema.model_json_schema(),
            "options": {
                "temperature": 0.4,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )

            if response.status_code == 404:
                raise OllamaAPIError(
                    f"Ollama model '{model}' was not found. "
                    f"Run: ollama pull {model}",
                    503,
                )

            if response.status_code >= 400:
                raise OllamaAPIError(
                    f"Ollama returned HTTP {response.status_code}: "
                    f"{response.text[:500]}",
                    502,
                )

            data = response.json()
            content = data.get("message", {}).get("content", "")

            if not content:
                raise OllamaAPIError(
                    "Ollama returned an empty response.",
                    502,
                )

            return self._parse_response(content, response_schema)

        except httpx.ConnectError as exc:
            raise OllamaAPIError(
                "Cannot connect to Ollama. Make sure Ollama is running "
                "on http://localhost:11434.",
                503,
            ) from exc

        except httpx.TimeoutException as exc:
            raise OllamaAPIError(
                "Ollama took too long to generate the recipe. Try again.",
                504,
            ) from exc

        except OllamaAPIError:
            raise

        except (ValueError, KeyError, TypeError) as exc:
            raise OllamaAPIError(
                f"Could not read Ollama's response: {exc}",
                502,
            ) from exc

        except httpx.HTTPError as exc:
            raise OllamaAPIError(
                f"Communication with Ollama failed: {exc}",
                502,
            ) from exc

    @staticmethod
    def _parse_response(
        content: str,
        response_schema: type[SchemaT],
    ) -> SchemaT:
        """Parse and validate JSON returned by Ollama."""

        cleaned = content.strip()

        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            cleaned,
            flags=re.IGNORECASE,
        ).strip()

        try:
            parsed = json.loads(cleaned)
            return response_schema.model_validate(parsed)

        except (json.JSONDecodeError, ValidationError) as exc:
            raise OllamaAPIError(
                f"Ollama returned invalid structured data: {exc}",
                502,
            ) from exc
