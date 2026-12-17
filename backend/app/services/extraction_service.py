import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import pytesseract
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import (
    ProcessingStatus,
)
from app.models import (
    Document,
    DocumentPage,
    ProcessingRun,
)
from app.processing.hybrid_extractor import extract_pdf_hybrid
from app.schemas.extraction import PDFExtractionResult
from app.services.storage_service import (
    SupabaseStorageService,
)


class DocumentNotFoundError(Exception):
    pass


class DocumentExtractionError(Exception):
    pass


async def extract_document(
    *,
    session: AsyncSession,
    storage: SupabaseStorageService,
    document_id: UUID,
) -> dict:
    """
    Execute a versioned hybrid PDF extraction run.

    Each attempt gets its own ProcessingRun and page records.
    Supports digital PDF extraction and OCR fallback.
    """

    result = await session.execute(select(Document).where(Document.id == document_id))

    document = result.scalar_one_or_none()

    if document is None:
        raise DocumentNotFoundError("Document was not found.")

    if document.storage_bucket != storage.bucket:
        raise DocumentExtractionError("Document storage bucket configuration mismatch.")

    # Record the processing attempt before external operations.
    run = ProcessingRun(
        document_id=document.id,
        status=ProcessingStatus.RUNNING,
        pipeline_version="0.1.0",
        model_provider=None,
        model_name=None,
        prompt_version=None,
        started_at=datetime.now(UTC),
    )

    session.add(run)
    await session.flush()

    processing_run_id = run.id

    await session.commit()

    try:
        # Supabase client is synchronous.
        content = await asyncio.to_thread(
            storage.download,
            document.storage_path,
        )

        # PyMuPDF processing is synchronous and CPU-bound.
        extraction: PDFExtractionResult = await asyncio.to_thread(
            extract_pdf_hybrid,
            content,
        )

        tesseract_version = await asyncio.to_thread(
            pytesseract.get_tesseract_version
        )

        page_records = []

        for page in extraction.pages:
            ocr_confidences = [
                word.confidence for word in page.words if word.confidence is not None
            ]

            ocr_metadata = None

            if ocr_confidences:
                ocr_metadata = {
                    "engine": "tesseract",
                    "engine_version": str(tesseract_version),
                    "language": "eng",
                    "dpi": 300,
                    "configuration": "--oem 3 --psm 6",
                    "average_word_confidence": (
                        sum(ocr_confidences) / len(ocr_confidences)
                    ),
                }
            metadata = {
                "extractor": (
                    "tesseract" if page.extraction_method == "ocr" else "pymupdf"
                ),
                "extractor_version": (
                    str(pytesseract.get_tesseract_version())
                    if page.extraction_method == "ocr"
                    else "1.0.0"
                ),
                "coordinate_system": page.coordinate_system,
                "blocks": [block.model_dump(mode="json") for block in page.blocks],
                "words": [word.model_dump(mode="json") for word in page.words],
                "quality": page.quality.model_dump(mode="json"),
                "ocr": ocr_metadata,
                "digital_extraction_quality": (
                    page.digital_extraction_quality.model_dump(mode="json")
                    if page.digital_extraction_quality
                    else None
                ),
            }

            page_record = DocumentPage(
                document_id=document.id,
                processing_run_id=processing_run_id,
                page_number=page.page_number,
                width=Decimal(str(page.dimensions.width)),
                height=Decimal(str(page.dimensions.height)),
                rotation=page.dimensions.rotation,
                extraction_method=page.extraction_method,
                extracted_text=page.full_text,
                extraction_metadata=metadata,
            )

            page_records.append(page_record)

        session.add_all(page_records)

        run.status = ProcessingStatus.SUCCEEDED
        run.completed_at = datetime.now(UTC)

        await session.commit()

        return {
            "document_id": document.id,
            "processing_run_id": processing_run_id,
            "status": run.status.value,
            "total_pages": extraction.total_pages,
            "extracted_pages": len(page_records),
            "ocr_required_pages": sum(
                1 for page in extraction.pages if page.extraction_method == "ocr"
            ),
        }

    except Exception as exc:
        await session.rollback()

        failed_run_result = await session.execute(
            select(ProcessingRun).where(ProcessingRun.id == processing_run_id)
        )

        failed_run = failed_run_result.scalar_one_or_none()

        if failed_run is not None:
            failed_run.status = ProcessingStatus.FAILED
            failed_run.error_code = "PDF_EXTRACTION_FAILED"
            failed_run.error_message = "Document extraction failed."
            failed_run.completed_at = datetime.now(UTC)

            await session.commit()

        if isinstance(exc, DocumentExtractionError):
            raise

        raise DocumentExtractionError(
            "Unable to complete document extraction."
        ) from exc
