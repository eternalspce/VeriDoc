import pymupdf
import pytest
from sqlalchemy import select

from app.db.enums import ProcessingStatus
from app.db.session import AsyncSessionLocal
from app.models import Document, DocumentPage, ProcessingRun
from app.services.extraction_service import (
    DocumentExtractionError,
    extract_document,
)


def create_invoice_pdf() -> bytes:
    document = pymupdf.open()

    page = document.new_page(
        width=595,
        height=842,
    )

    page.insert_text(
        (72, 100),
        "Invoice Number: INV-2026-001",
    )

    page.insert_text(
        (72, 150),
        "Total Amount: 11800.00",
    )

    content = document.tobytes()
    document.close()

    return content


class FakeStorage:
    bucket = "test-bucket"

    def __init__(self, content):
        self.content = content

    def download(self, path):
        return self.content


@pytest.mark.asyncio
async def test_document_extraction_persistence():
    content = create_invoice_pdf()
    storage = FakeStorage(content)

    document_id = None

    async with AsyncSessionLocal() as session:
        document = Document(
            original_filename="test-invoice.pdf",
            storage_bucket="test-bucket",
            storage_path="test/invoice.pdf",
            mime_type="application/pdf",
            size_bytes=len(content),
            sha256="b" * 64,
            page_count=1,
        )

        session.add(document)
        await session.commit()
        await session.refresh(document)

        document_id = document.id

        result = await extract_document(
            session=session,
            storage=storage,
            document_id=document_id,
        )

        assert result["status"] == "succeeded"
        assert result["total_pages"] == 1
        assert result["extracted_pages"] == 1
        assert result["ocr_required_pages"] == 0

        page_result = await session.execute(
            select(DocumentPage).where(DocumentPage.document_id == document_id)
        )

        extracted_page = page_result.scalar_one()

        assert extracted_page.page_number == 1

        assert "INV-2026-001" in extracted_page.extracted_text

        assert extracted_page.extraction_method.value == ("digital_pdf")

        assert "words" in extracted_page.extraction_metadata
        assert "blocks" in extracted_page.extraction_metadata
        assert "quality" in extracted_page.extraction_metadata

        run_result = await session.execute(
            select(ProcessingRun).where(ProcessingRun.id == result["processing_run_id"])
        )

        run = run_result.scalar_one()

        assert run.status == ProcessingStatus.SUCCEEDED
        assert run.completed_at is not None

        # Clean up test records.
        await session.delete(extracted_page)
        await session.flush()

        await session.delete(run)
        await session.flush()

        await session.delete(document)
        await session.commit()


@pytest.mark.asyncio
async def test_failed_download_records_failed_processing_run():
    class BrokenStorage:
        bucket = "test-bucket"

        def download(self, path):
            raise RuntimeError("Simulated storage failure")

    async with AsyncSessionLocal() as session:
        document = Document(
            original_filename="failure-test.pdf",
            storage_bucket="test-bucket",
            storage_path="test/failure.pdf",
            mime_type="application/pdf",
            size_bytes=100,
            sha256="c" * 64,
            page_count=1,
        )

        session.add(document)
        await session.commit()
        await session.refresh(document)

        document_id = document.id

        with pytest.raises(DocumentExtractionError):
            await extract_document(
                session=session,
                storage=BrokenStorage(),
                document_id=document_id,
            )

        result = await session.execute(
            select(ProcessingRun).where(ProcessingRun.document_id == document_id)
        )

        run = result.scalar_one()

        assert run.status == ProcessingStatus.FAILED
        assert run.error_code == "PDF_EXTRACTION_FAILED"
        assert run.completed_at is not None

        await session.delete(run)
        await session.flush()

        await session.delete(document)
        await session.commit()
