import pymupdf
import pytest

from app.db.session import AsyncSessionLocal
from app.services.document_service import register_document


class FakeStorage:
    def __init__(self):
        self.uploaded = []
        self.deleted = []

    @property
    def bucket(self):
        return "test-bucket"

    def upload(self, path, content):
        self.uploaded.append((path, content))

    def delete(self, path):
        self.deleted.append(path)


def create_valid_pdf() -> bytes:
    document = pymupdf.open()

    page = document.new_page()
    page.insert_text((72, 72), "VeriDoc Test Invoice")

    content = document.tobytes()

    document.close()

    return content


@pytest.mark.asyncio
async def test_document_is_persisted_with_storage_reference():
    storage = FakeStorage()

    content = create_valid_pdf()

    async with AsyncSessionLocal() as session:
        document = await register_document(
            session=session,
            storage=storage,
            content=content,
            original_filename="invoice.pdf",
            page_count=1,
        )

        try:
            assert document.id is not None
            assert document.sha256 is not None
            assert document.size_bytes == len(content)

            assert document.storage_bucket == "test-bucket"

            assert document.storage_path.startswith(f"documents/{document.id}/")

            assert len(storage.uploaded) == 1

            assert storage.uploaded[0][1] == content

        finally:
            await session.delete(document)
            await session.commit()
