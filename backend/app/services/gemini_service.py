
"""Google Gemini multimodal AI service wrapper."""

import asyncio
from typing import TypeVar

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GeminiNotConfiguredError(Exception):
    """Raised when GEMINI_API_KEY is missing or invalid."""

    def __init__(
        self,
        message: str = (
            "GEMINI_API_KEY is not configured. "
            "Set a valid Gemini API key in your .env file."
        ),
    ) -> None:
        super().__init__(message)
        self.message = message


class GeminiAPIError(Exception):
    """Raised when Gemini API inference fails."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GeminiService:
    """Wrapper around google-genai for structured multimodal reasoning."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _create_client(self) -> genai.Client:
        if not self.settings.is_gemini_configured:
            raise GeminiNotConfiguredError()

        return genai.Client(
            api_key=self.settings.gemini_api_key.strip()
        )

    async def generate_structured_from_image(
        self,
        *,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
        response_schema: type[SchemaT],
        system_instruction: str | None = None,
    ) -> SchemaT:
        """Send an image to Gemini with retries for temporary failures."""

        client = self._create_client()

        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type=mime_type,
        )

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=response_schema,
        )

        max_attempts = 4
        retryable_status_codes = {500, 502, 503, 504}

        for attempt in range(max_attempts):
            try:
                response = await client.aio.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=[image_part, prompt],
                    config=config,
                )

                return self._parse_structured_response(
                    response,
                    response_schema,
                )

            
            except errors.APIError as exc:
                # Temporary diagnostic logging
                print("\n========== GEMINI DEBUG ==========")
                print("GEMINI RAW ERROR:", repr(exc))
                print("GEMINI ERROR CODE:", getattr(exc, "code", None))
                print("GEMINI ERROR MESSAGE:", getattr(exc, "message", None))
                print("==================================\n")

                mapped_error = self._map_api_error(exc)
                code = getattr(exc, "code", None)


                if (
                    code in retryable_status_codes
                    and attempt < max_attempts - 1
                ):
                    await asyncio.sleep(2 ** (attempt + 1))
                    continue

                raise mapped_error from exc

            except GeminiAPIError:
                raise

            except Exception as exc:
                raise GeminiAPIError(
                    f"Failed to communicate with Gemini API: {exc}",
                    status_code=502,
                ) from exc

        raise GeminiAPIError(
            "Gemini service is temporarily unavailable. Please try again later.",
            status_code=503,
        )

    
    @staticmethod
    def _map_api_error(exc: errors.APIError) -> GeminiAPIError:
        """Translate Gemini API errors into HTTP-friendly errors."""

        code = getattr(exc, "code", None)
        detail = str(exc)
        lowered = detail.lower()

        if (
            code in (401, 403)
            or "api_key_invalid" in lowered
            or "api key not valid" in lowered
        ):
            return GeminiAPIError(
                "Gemini API key is invalid or unauthorized. "
                "Please verify GEMINI_API_KEY.",
                status_code=401,
            )

        if (
            code == 429
            or "resource_exhausted" in lowered
            or "quota" in lowered
        ):
            return GeminiAPIError(
                "Gemini API quota or rate limit exceeded. "
                "Please wait and try again.",
                status_code=429,
            )

        if code == 404:
            return GeminiAPIError(
                f"Configured Gemini model was not found: {detail}",
                status_code=502,
            )

        
        if code == 503:
            return GeminiAPIError(
                f"Gemini returned 503. Original error: {detail}",
                status_code=503,
            )


        if code in (500, 502, 504):
            return GeminiAPIError(
                f"Gemini API error (status {code}): {detail}",
                status_code=502,
            )

        return GeminiAPIError(
            f"Gemini API error (status {code or 'unknown'}): {detail}",
            status_code=502,
        )

    
    @staticmethod
    def _parse_structured_response(
        response: types.GenerateContentResponse,
        response_schema: type[SchemaT],
    ) -> SchemaT:
        """Parse Gemini's structured JSON response into the requested schema."""

        parsed = getattr(response, "parsed", None)

        if isinstance(parsed, response_schema):
            return parsed

        if isinstance(parsed, dict):
            return response_schema.model_validate(parsed)

        response_text = getattr(response, "text", None)

        if not response_text:
            raise GeminiAPIError(
                "Gemini returned an empty response.",
                status_code=502,
            )

        try:
            return response_schema.model_validate_json(response_text)
        except ValidationError as exc:
            raise GeminiAPIError(
                f"Gemini returned an invalid structured response: {exc}",
                status_code=502,
            ) from exc
