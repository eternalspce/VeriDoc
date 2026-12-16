from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    TESSERACT_CMD: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    app_name: str = "VeriDoc"
    app_version: str = "0.1.0"
    environment: str = "development"

    api_v1_prefix: str = "/api/v1"

    cors_origins: list[str] = ["http://localhost:5173"]

    database_url: str = Field(min_length=1)

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    max_upload_size_mb: int = 15

    supabase_url: str | None = None

    supabase_service_role_key: str | None = None

    supabase_storage_bucket: str = "veridoc-documents"

    max_pdf_pages: int = 200


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
