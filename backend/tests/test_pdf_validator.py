import pymupdf
import pytest

from app.processing.pdf_validator import (
    InvalidPDFError,
    validate_pdf,
)


def create_valid_pdf() -> bytes:
    """Create a genuine one-page PDF for testing."""

    document = pymupdf.open()

    page = document.new_page()

    page.insert_text(
        (72, 72),
        "VeriDoc Test Invoice",
    )

    content = document.tobytes()

    document.close()

    return content


def test_valid_pdf_returns_page_count():
    content = create_valid_pdf()

    result = validate_pdf(
        content,
        max_pages=200,
    )

    assert result == 1


def test_empty_file_is_rejected():
    with pytest.raises(InvalidPDFError):
        validate_pdf(b"", max_pages=200)


def test_invalid_pdf_header_is_rejected():
    with pytest.raises(InvalidPDFError):
        validate_pdf(
            b"This is not a PDF",
            max_pages=200,
        )


def test_corrupted_pdf_is_rejected():
    with pytest.raises(InvalidPDFError):
        validate_pdf(
            b"%PDF-1.7 invalid content",
            max_pages=200,
        )


def test_page_limit_is_enforced():
    document = pymupdf.open()

    document.new_page()
    document.new_page()

    content = document.tobytes()

    document.close()

    with pytest.raises(InvalidPDFError):
        validate_pdf(
            content,
            max_pages=1,
        )
