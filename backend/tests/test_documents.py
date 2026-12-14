
import uuid

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_development_user
from app.api.v1.endpoints.documents import get_document_storage
from app.db.session import get_db
from app.main import app
from app.models import User


class FakeStorage:
    def __init__(self):
        self.uploaded = []

    def upload(self, path, content):
        self.uploaded.append((path, content))

    def delete(self, path):
        pass


@pytest.fixture
def client():
    fake_storage = FakeStorage()

    fake_user = User(
        id=uuid.uuid4(),
        external_auth_id="test-user",
        email="test@example.com",
        display_name="Test User",
    )

    async def override_db():
        yield None

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_document_storage] = (
        lambda: fake_storage
    )
    app.dependency_overrides[get_development_user] = (
        lambda: fake_user
    )

    with TestClient(app) as test_client:
        yield test_client, fake_storage

    app.dependency_overrides.clear()


def test_upload_rejects_invalid_pdf(client):
    test_client, storage = client

    response = test_client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "invoice.pdf",
                b"not a real pdf",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 422
    assert storage.uploaded == []


def test_upload_rejects_wrong_extension(client):
    test_client, storage = client

    response = test_client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "invoice.txt",
                b"some content",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415
    assert storage.uploaded == []


def test_upload_rejects_unsupported_mime_type(client):
    test_client, storage = client

    response = test_client.post(
        "/api/v1/documents/upload",
        files={
            "file": (
                "invoice.pdf",
                b"%PDF-1.7 some content",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415
    assert storage.uploaded == []
