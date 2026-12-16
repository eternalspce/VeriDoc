from pathlib import Path

import pymupdf
import pytest

from app.processing.hybrid_extractor import extract_pdf_hybrid

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SCANNED_PDF = FIXTURES_DIR / "sample_invoice_scanned.pdf"


def create_digital_pdf() -> bytes:
    """Create a PDF with selectable digital text."""
    document = pymupdf.open()

    page = document.new_page(width=595, height=842)

    page.insert_text(
        (72, 100),
        "Invoice Number: INV-2026-001",
        fontsize=12,
    )
    page.insert_text(
        (72, 140),
        "Total Amount: 11800.00",
        fontsize=12,
    )

    content = document.tobytes()
    document.close()

    return content


def combine_pdfs(*pdf_contents: bytes) -> bytes:
    """Combine multiple PDFs into one multipage PDF."""
    combined = pymupdf.open()

    try:
        for content in pdf_contents:
            source = pymupdf.open(
                stream=content,
                filetype="pdf",
            )
            try:
                combined.insert_pdf(source)
            finally:
                source.close()

        return combined.tobytes()

    finally:
        combined.close()


@pytest.fixture
def scanned_pdf_content():
    assert SCANNED_PDF.exists(), f"Scanned PDF fixture not found: {SCANNED_PDF}"
    return SCANNED_PDF.read_bytes()


def test_digital_pdf_uses_digital_extraction():
    result = extract_pdf_hybrid(
        create_digital_pdf(),
        ocr_dpi=150,
    )

    assert result.total_pages == 1
    assert result.extraction_method == "digital_pdf"

    page = result.pages[0]

    assert page.extraction_method == "digital_pdf"
    assert "INV-2026-001" in page.full_text
    assert page.digital_extraction_quality is None


def test_scanned_pdf_uses_ocr(scanned_pdf_content):
    result = extract_pdf_hybrid(
        scanned_pdf_content,
        ocr_dpi=150,
    )

    assert result.total_pages >= 1
    assert result.extraction_method == "hybrid"

    for page in result.pages:
        assert page.extraction_method == "ocr"
        assert page.digital_extraction_quality is not None
        assert len(page.full_text.strip()) > 0
        assert len(page.words) > 0


def test_mixed_pdf_uses_both_extraction_methods(
    scanned_pdf_content,
):
    digital_pdf = create_digital_pdf()

    mixed_pdf = combine_pdfs(
        digital_pdf,
        scanned_pdf_content,
    )

    result = extract_pdf_hybrid(
        mixed_pdf,
        ocr_dpi=150,
    )

    assert result.total_pages >= 2
    assert result.extraction_method == "hybrid"

    methods = [page.extraction_method for page in result.pages]

    assert methods[0] == "digital_pdf"
    assert "ocr" in methods

    assert any(method == "digital_pdf" for method in methods)
    assert any(method == "ocr" for method in methods)


def test_empty_pdf_is_rejected():
    with pytest.raises(ValueError):
        extract_pdf_hybrid(b"")


def test_invalid_pdf_is_rejected():
    with pytest.raises(ValueError):
        extract_pdf_hybrid(b"This is not a valid PDF")
