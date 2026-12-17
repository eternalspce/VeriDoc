from pathlib import Path

import pymupdf
import pytest

from app.processing.evidence import select_evidence
from app.processing.ocr_extractor import (
    extract_page_with_ocr,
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

    assert page.blocks

    for block in page.blocks:
        assert block.lines

        for line in block.lines:
            assert line.text.strip()
            assert line.paragraph_number is not None
            assert line.words

            assert all(
                word.block_number == line.block_number
                and word.paragraph_number == line.paragraph_number
                and word.line_number == line.line_number
                for word in line.words
            )

            assert line.bbox.x0 <= line.bbox.x1
            assert line.bbox.y0 <= line.bbox.y1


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
    document = pymupdf.open()
    document.new_page()

    try:
        with pytest.raises(ValueError):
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


def test_ocr_extracts_line_level_text(scanned_pdf_content):
    result = extract_pdf_with_ocr(scanned_pdf_content)

    page = result[0]

    lines = [line for block in page.blocks for line in block.lines]

    assert lines
    assert all(line.text.strip() for line in lines)

    reconstructed_text = "\n".join(line.text for line in lines)

    assert reconstructed_text == page.full_text


def create_rotated_test_pdf(rotation: int) -> bytes:
    document = pymupdf.open()

    page = document.new_page(
        width=595,
        height=842,
    )

    page.insert_text(
        (72, 100),
        "COORDINATE TEST INVOICE",
        fontsize=18,
    )

    page.set_rotation(rotation)

    content = document.tobytes()
    document.close()

    return content


@pytest.mark.parametrize(
    ("rotation", "expected_width", "expected_height"),
    [
        (0, 595, 842),
        (90, 842, 595),
        (180, 595, 842),
        (270, 842, 595),
    ],
)
def test_ocr_rotated_page_coordinates(
    rotation,
    expected_width,
    expected_height,
):
    content = create_rotated_test_pdf(rotation)

    result = extract_pdf_with_ocr(
        content,
        dpi=150,
    )

    page = result[0]
    dimensions = page.dimensions

    assert dimensions.rotation == rotation
    assert dimensions.width == pytest.approx(expected_width)
    assert dimensions.height == pytest.approx(expected_height)

    def assert_bbox_within_page(bbox):
        assert bbox.x0 >= -0.01
        assert bbox.y0 >= -0.01
        assert bbox.x1 <= dimensions.width + 0.01
        assert bbox.y1 <= dimensions.height + 0.01
        assert bbox.x0 <= bbox.x1
        assert bbox.y0 <= bbox.y1

    for word in page.words:
        assert_bbox_within_page(word.bbox)

    for block in page.blocks:
        assert_bbox_within_page(block.bbox)

        for line in block.lines:
            assert_bbox_within_page(line.bbox)

            for word in line.words:
                assert_bbox_within_page(word.bbox)


def test_ocr_evidence_coordinates_are_within_page():
    content = create_rotated_test_pdf(90)

    result = extract_pdf_with_ocr(
        content,
        dpi=150,
    )

    page = result[0]

    assert page.words

    target_text = page.words[0].text

    evidence = select_evidence(
        page,
        target_text,
    )

    assert evidence.status == "found"
    assert len(evidence.candidates) == 1

    candidate = evidence.candidates[0]
    dimensions = page.dimensions

    assert candidate.extraction_method == "ocr"
    assert candidate.coordinate_system == page.coordinate_system

    assert candidate.bbox.x0 >= -0.01
    assert candidate.bbox.y0 >= -0.01
    assert candidate.bbox.x1 <= dimensions.width + 0.01
    assert candidate.bbox.y1 <= dimensions.height + 0.01


def test_ocr_coordinates_at_300_dpi(scanned_pdf_content):
    result = extract_pdf_with_ocr(
        scanned_pdf_content,
        dpi=300,
    )

    page = result[0]

    assert page.words

    for word in page.words:
        assert word.bbox.x0 >= -0.01
        assert word.bbox.y0 >= -0.01
        assert word.bbox.x1 <= page.dimensions.width + 0.01
        assert word.bbox.y1 <= page.dimensions.height + 0.01
