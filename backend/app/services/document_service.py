import asyncio
import hashlib
import logging
import re
from pathlib import PurePosixPath
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document
from app.services.storage_service import (
    SupabaseStorageService,
)

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_PAGE_COUNT = 500


class DuplicateDocumentError(Exception):
    """Raised when the same owner's document already exists."""


class InvalidDocumentError(Exception):
    """Raised when the uploaded document is invalid."""


def calculate_sha256(content: bytes) -> str:
    """Calculate SHA-256 fingerprint of the original file bytes."""
    return hashlib.sha256(content).hexdigest()


def sanitize_filename(filename: str | None) -> str:
    """Sanitize the original filename for metadata storage."""

    if not filename:
        return "document.pdf"

    filename = filename.replace("\\", "/")
    filename = PurePosixPath(filename).name

    filename = re.sub(
        r"[^a-zA-Z0-9._-]",
        "_",
        filename,
    )

    filename = filename.strip("._")

    if not filename:
        return "document.pdf"

    return filename[:255]


def validate_document(
    *,
    content: bytes,
    page_count: int,
    original_filename: str,
) -> None:
    """
    Perform basic document validation.

    PDF structural validation should also be performed
    by the PDF processing layer before registration.
    """

    if not content:
        raise InvalidDocumentError("Uploaded file is empty.")

    if len(content) > MAX_FILE_SIZE:
        raise InvalidDocumentError(
            "File size exceeds the maximum allowed limit of 10 MB."
        )

    if not content.startswith(b"%PDF-"):
        raise InvalidDocumentError("Invalid PDF file signature.")

    if not original_filename.lower().endswith(".pdf"):
        raise InvalidDocumentError("Only PDF files are allowed.")

    if page_count < 1:
        raise InvalidDocumentError("PDF must contain at least one page.")

    if page_count > MAX_PAGE_COUNT:
        raise InvalidDocumentError(
            f"PDF cannot contain more than {MAX_PAGE_COUNT} pages."
        )


async def register_document(
    *,
    session: AsyncSession,
    storage: SupabaseStorageService,
    content: bytes,
    original_filename: str,
    page_count: int,
    uploaded_by: UUID | None = None,
) -> Document:
    """
    Upload a PDF and persist its metadata.

    Workflow:
        1. Validate the uploaded document.
        2. Calculate SHA-256.
        3. Check for existing documents.
        4. Generate a unique storage path.
        5. Upload to Supabase Storage.
        6. Persist metadata in PostgreSQL.
        7. Compensate for database failures by deleting
           the uploaded storage object.

    Storage and database operations are not atomic.
    """

    # --------------------------------------------------
    # 1. Validate document
    # --------------------------------------------------

    validate_document(
        content=content,
        page_count=page_count,
        original_filename=original_filename,
    )

    # --------------------------------------------------
    # 2. Calculate SHA-256
    # --------------------------------------------------

    sha256 = calculate_sha256(content)

    # --------------------------------------------------
    # 3. Check for duplicate documents
    # --------------------------------------------------

    if uploaded_by is not None:
        result = await session.execute(
            select(Document.id).where(
                Document.uploaded_by == uploaded_by,
                Document.sha256 == sha256,
            )
        )

        if result.scalar_one_or_none() is not None:
            raise DuplicateDocumentError("This document has already been uploaded.")

    # --------------------------------------------------
    # 4. Generate document ID and storage path
    # --------------------------------------------------

    document_id = uuid4()

    storage_path = f"documents/{document_id}/{uuid4()}.pdf"

    document = Document(
        id=document_id,
        uploaded_by=uploaded_by,
        original_filename=sanitize_filename(original_filename),
        storage_bucket=storage.bucket,
        storage_path=storage_path,
        mime_type="application/pdf",
        size_bytes=len(content),
        sha256=sha256,
        page_count=page_count,
    )

    # --------------------------------------------------
    # 5. Upload document to Supabase Storage
    # --------------------------------------------------

    try:
        await asyncio.to_thread(
            storage.upload,
            storage_path,
            content,
        )

    except Exception:
        logger.exception("Failed to upload document to Supabase Storage.")
        raise

    # --------------------------------------------------
    # 6. Save metadata in PostgreSQL
    # --------------------------------------------------

    try:
        session.add(document)
        await session.commit()

    except IntegrityError as exc:
        await session.rollback()

        # A concurrent request may have registered
        # the same document after our initial check.
        try:
            await asyncio.to_thread(
                storage.delete,
                storage_path,
            )
        except Exception:
            logger.exception(
                "Failed to clean up duplicate document: %s",
                storage_path,
            )

        if uploaded_by is not None:
            duplicate_result = await session.execute(
                select(Document.id).where(
                    Document.uploaded_by == uploaded_by,
                    Document.sha256 == sha256,
                )
            )

            if duplicate_result.scalar_one_or_none() is not None:
                raise DuplicateDocumentError(
                    "This document has already been uploaded."
                ) from exc

        raise

    except Exception:
        await session.rollback()

        # Compensating action:
        # remove the uploaded object if database persistence fails.
        try:
            await asyncio.to_thread(
                storage.delete,
                storage_path,
            )
        except Exception:
            logger.exception(
                "Failed to clean up orphaned storage object: %s",
                storage_path,
            )

        raise

    # --------------------------------------------------
    # 7. Refresh committed database object
    # --------------------------------------------------

    await session.refresh(document)

    return document
