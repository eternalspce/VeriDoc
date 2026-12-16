from pathlib import Path

import pytest

from app.processing.ocr_extractor import (
    extract_pdf_with_ocr,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SCANNED_PDF = FIXTURES_DIR / "sample_invoice_scanned.pdf"


@pytest.fixture
def scanned_pdf_content():
    assert SCANNED_PDF.exists(), f"Scanned PDF fixture not found: {SCANNED_PDF}"
    return SCANNED_PDF.read_bytes()


def test_ocr_extracts_text_from_scanned_pdf(scanned_pdf_content):
    result = extract_pdf_with_ocr(
        scanned_pdf_content,
        dpi=150,
    )

    assert len(result) > 0

    page = result[0]

    assert page.extraction_method == "ocr"
    assert len(page.full_text.strip()) > 0
    assert len(page.words) > 0


def test_ocr_returns_word_confidence(scanned_pdf_content):
    result = extract_pdf_with_ocr(
        scanned_pdf_content,
        dpi=150,
    )

    words_with_confidence = [
        word for word in result[0].words if word.confidence is not None
    ]

    assert words_with_confidence

    for word in words_with_confidence:
        assert 0 <= word.confidence <= 100


def test_ocr_bounding_boxes_are_within_page(scanned_pdf_content):
    result = extract_pdf_with_ocr(
        scanned_pdf_content,
        dpi=150,
    )

    page = result[0]

    for word in page.words:
        assert 0 <= word.bbox.x0 <= page.dimensions.width
        assert 0 <= word.bbox.y0 <= page.dimensions.height
        assert word.bbox.x1 <= page.dimensions.width
        assert word.bbox.y1 <= page.dimensions.height
        assert word.bbox.x1 >= word.bbox.x0
        assert word.bbox.y1 >= word.bbox.y0


def test_ocr_character_offsets_are_valid(scanned_pdf_content):
    result = extract_pdf_with_ocr(
        scanned_pdf_content,
        dpi=150,
    )

    page = result[0]

    for word in page.words:
        if word.start_char is not None:
            assert word.end_char is not None
            assert word.start_char < word.end_char

            extracted_text = page.full_text[word.start_char : word.end_char]

            assert extracted_text == word.text


@pytest.mark.parametrize("dpi", [149, 601, 100, 700])
def test_ocr_rejects_invalid_dpi(dpi):
    import fitz

    document = fitz.open()
    document.new_page()

    try:
        with pytest.raises(ValueError):
            from app.processing.ocr_extractor import (
                extract_page_with_ocr,
            )

            extract_page_with_ocr(
                document[0],
                page_number=1,
                dpi=dpi,
            )
    finally:
        document.close()


def test_ocr_rejects_empty_pdf():
    with pytest.raises(ValueError):
        extract_pdf_with_ocr(b"")


def test_ocr_rejects_invalid_pdf():
    with pytest.raises(ValueError):
        extract_pdf_with_ocr(b"This is not a PDF")
