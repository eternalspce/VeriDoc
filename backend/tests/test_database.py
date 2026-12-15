from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text

from app.db.enums import (
    EvidenceSourceType,
    ExtractionMethod,
)
from app.db.session import AsyncSessionLocal, engine
from app.models import (
    Document,
    DocumentPage,
    ExtractedField,
    FieldEvidence,
    ProcessingRun,
    User,
)


@pytest.mark.asyncio
async def test_database_connection():
    async with engine.connect() as connection:
        result = await connection.execute(text("SELECT 1"))

        assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_document_extraction_evidence_persistence():
    async with AsyncSessionLocal() as session:
        transaction = await session.begin()

        try:
            unique_id = uuid4()

            # 1. Create user
            user = User(
                external_auth_id=f"test-{unique_id}",
                email=f"{unique_id}@example.com",
                display_name="Test User",
            )

            session.add(user)
            await session.flush()

            # 2. Create document
            document = Document(
                uploaded_by=user.id,
                original_filename="invoice.pdf",
                storage_bucket="veridoc-documents",
                storage_path=f"test/{unique_id}/invoice.pdf",
                mime_type="application/pdf",
                size_bytes=1024,
                sha256="a" * 64,
                page_count=1,
            )

            session.add(document)
            await session.flush()

            # 3. Create processing run first
            run = ProcessingRun(
                document_id=document.id,
                pipeline_version="0.1.0",
                model_provider="google",
                model_name="gemini-2.5-flash",
                prompt_version="v1",
            )

            session.add(run)
            await session.flush()

            # 4. Create document page linked to the processing run
            page = DocumentPage(
                document_id=document.id,
                processing_run_id=run.id,
                page_number=1,
                width=Decimal("612"),
                height=Decimal("792"),
                extraction_method=ExtractionMethod.DIGITAL_PDF,
                extracted_text="Invoice No: INV-001",
            )

            session.add(page)
            await session.flush()

            # 5. Create extracted field
            field = ExtractedField(
                processing_run_id=run.id,
                field_key="invoice_number",
                occurrence_index=0,
                value_type="string",
                raw_value="INV-001",
                value="INV-001",
                normalized_value="INV-001",
            )

            session.add(field)
            await session.flush()

            # 6. Attach source evidence
            evidence = FieldEvidence(
                extracted_field_id=field.id,
                page_id=page.id,
                source_type=EvidenceSourceType.TEXT,
                source_text="Invoice No: INV-001",
                x0=Decimal("120"),
                y0=Decimal("150"),
                x1=Decimal("300"),
                y1=Decimal("175"),
            )

            session.add(evidence)
            await session.flush()

            # 7. Verify evidence persisted
            count = await session.scalar(
                select(func.count())
                .select_from(FieldEvidence)
                .where(FieldEvidence.extracted_field_id == field.id)
            )

            assert count == 1

            assert document.id is not None
            assert page.id is not None
            assert run.id is not None
            assert field.value == "INV-001"
            assert evidence.source_text == "Invoice No: INV-001"

        finally:
            # Keep the test database clean.
            await transaction.rollback()
