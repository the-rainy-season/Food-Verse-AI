"""Application configuration loaded securely from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DB_PATH = BACKEND_DIR / "data" / "food_verse.db"

_PLACEHOLDER_PREFIXES = ("your_", "replace_", "example_")


class Settings(BaseSettings):
    """Centralized settings loaded from .env and process environment."""

    app_name: str = "Food Verse AI"
    app_version: str = "0.1.0"
    debug: bool = False

    # AI & External APIs

    # Google Gemini (optional backup)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"

    # Local Ollama AI
    ollama_base_url: str = "http://localhost:11434"
    ollama_vision_model: str = "qwen2.5vl:3b"
    ollama_text_model: str = "llama3.2:3b"

    # USDA Nutrition Database
    usda_api_key: str = ""

    # Storage & Uploads
    database_url: str = f"sqlite+aiosqlite:///{DEFAULT_DB_PATH.as_posix()}"
    max_image_size_mb: int = 10

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=(
            str(PROJECT_ROOT / ".env"),
            str(BACKEND_DIR / ".env"),
        ),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_gemini_configured(self) -> bool:
        """Return True if a non-placeholder Gemini API key is configured."""
        key = self.gemini_api_key.strip()
        if not key:
            return False
        lowered = key.lower()
        return not lowered.startswith(_PLACEHOLDER_PREFIXES)

    @property
    def is_usda_configured(self) -> bool:
        """Return True if a non-placeholder USDA API key is configured."""
        key = self.usda_api_key.strip()
        if not key:
            return False
        lowered = key.lower()
        return not lowered.startswith(_PLACEHOLDER_PREFIXES)

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
