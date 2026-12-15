import logging
from functools import lru_cache

from supabase import Client, create_client

from app.core.config import settings

logger = logging.getLogger(__name__)


class StorageOperationError(Exception):
    """Raised when a Supabase storage operation fails."""


class StorageConfigurationError(Exception):
    """Raised when storage credentials are unavailable."""


class SupabaseStorageService:
    """Private object storage implementation using Supabase."""

    def __init__(self, client: Client, bucket: str):
        self.client = client
        self.bucket = bucket

    def upload(self, path: str, content: bytes) -> None:
        """Upload a PDF to the configured private bucket."""

        try:
            self.client.storage.from_(self.bucket).upload(
                path,
                content,
                file_options={
                    "content-type": "application/pdf",
                    "cache-control": "3600",
                    "upsert": "false",
                },
            )

            logger.info("Document uploaded successfully: %s", path)

        except Exception as exc:
            logger.exception("Supabase document upload failed: %s", path)

            raise StorageOperationError(
                "Unable to upload document to object storage."
            ) from exc

    def delete(self, path: str) -> None:
        """Delete an uploaded object during compensation."""

        try:
            self.client.storage.from_(self.bucket).remove([path])

            logger.info("Document deleted successfully: %s", path)

        except Exception as exc:
            logger.exception("Supabase document deletion failed: %s", path)

            raise StorageOperationError(
                "Unable to delete document from object storage."
            ) from exc

    def download(self, path: str) -> bytes:
        """Download a private document from Supabase Storage."""

        try:
            response = self.client.storage.from_(self.bucket).download(path)

            if not isinstance(response, bytes):
                raise TypeError("Storage returned an unexpected response.")

            return response

        except Exception as exc:
            raise StorageOperationError(
                "Unable to download document from storage."
            ) from exc


@lru_cache
def get_storage_service() -> SupabaseStorageService:
    """Create and cache the Supabase storage client."""

    if not settings.supabase_url:
        raise StorageConfigurationError("Supabase URL is not configured.")

    if not settings.supabase_service_role_key:
        raise StorageConfigurationError(
            "Supabase backend credentials are not configured."
        )

    if not settings.supabase_storage_bucket:
        raise StorageConfigurationError("Supabase storage bucket is not configured.")

    try:
        client = create_client(
            settings.supabase_url,
            settings.supabase_service_role_key,
        )

        return SupabaseStorageService(
            client=client,
            bucket=settings.supabase_storage_bucket,
        )

    except Exception as exc:
        raise StorageConfigurationError(
            "Unable to initialize Supabase storage client."
        ) from exc
