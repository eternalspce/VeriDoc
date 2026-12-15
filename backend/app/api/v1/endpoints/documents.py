from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.api.dependencies import get_development_user
from app.core.config import settings
from app.db.session import get_db
from app.models import User
from app.processing.pdf_validator import (
    InvalidPDFError,
    validate_pdf,
)
from app.schemas.document import DocumentUploadResponse
from app.schemas.extraction import ExtractionRunResponse
from app.services.document_service import (
    DuplicateDocumentError,
    register_document,
)
from app.services.extraction_service import (
    DocumentExtractionError,
    DocumentNotFoundError,
    extract_document,
)
from app.services.storage_service import (
    StorageOperationError,
    SupabaseStorageService,
    get_storage_service,
)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


def get_document_storage() -> SupabaseStorageService:
    return get_storage_service()


async def read_upload(
    file: UploadFile,
    max_size_bytes: int,
) -> bytes:
    """Read uploaded content with a strict size limit."""

    chunks = []
    total_size = 0

    while True:
        chunk = await file.read(1024 * 1024)

        if not chunk:
            break

        total_size += len(chunk)

        if total_size > max_size_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Uploaded file exceeds the permitted size.",
            )

        chunks.append(chunk)

    if total_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    return b"".join(chunks)


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db),
    storage: SupabaseStorageService = Depends(get_document_storage),
    current_user: User = Depends(get_development_user),
):
    filename = file.filename or "document.pdf"

    try:
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Only PDF files are accepted.",
            )

        if file.content_type not in (
            "application/pdf",
            "application/octet-stream",
        ):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Unsupported content type.",
            )

        max_size = settings.max_upload_size_mb * 1024 * 1024

        content = await read_upload(file, max_size)

        page_count = await run_in_threadpool(
            validate_pdf,
            content,
            settings.max_pdf_pages,
        )

        document = await register_document(
            session=session,
            storage=storage,
            content=content,
            original_filename=filename,
            page_count=page_count,
            uploaded_by=current_user.id,
        )

        return document

    except HTTPException:
        raise

    except InvalidPDFError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except DuplicateDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except StorageOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Document storage operation failed.",
        ) from exc

    finally:
        await file.close()


@router.post(
    "/{document_id}/extract",
    response_model=ExtractionRunResponse,
)
async def extract_uploaded_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_db),
    storage: SupabaseStorageService = Depends(get_document_storage),
):
    if settings.environment != "development":
        raise HTTPException(
            status_code=503,
            detail="Extraction authentication is not configured.",
        )

    try:
        result = await extract_document(
            session=session,
            storage=storage,
            document_id=document_id,
        )

        return result

    except DocumentNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except DocumentExtractionError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc
