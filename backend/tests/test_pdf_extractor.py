import pymupdf
import pytest

from app.processing.pdf_extractor import (
    extract_pdf,
)


def create_test_pdf() -> bytes:
    document = pymupdf.open()

    page = document.new_page(
        width=595,
        height=842,
    )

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


def test_extract_pdf_page_count():
    result = extract_pdf(create_test_pdf())

    assert result.total_pages == 1
    assert len(result.pages) == 1


def test_extract_pdf_text():
    result = extract_pdf(create_test_pdf())

    page = result.pages[0]

    assert "INV-2026-001" in page.full_text
    assert "11800.00" in page.full_text


def test_extract_pdf_words():
    result = extract_pdf(create_test_pdf())

    words = result.pages[0].words

    extracted_text = [word.text for word in words]

    assert "Invoice" in extracted_text
    assert "Number:" in extracted_text
    assert "INV-2026-001" in extracted_text


def test_extract_pdf_blocks():
    result = extract_pdf(create_test_pdf())

    blocks = result.pages[0].blocks

    assert len(blocks) >= 1

    assert any("INV-2026-001" in block.text for block in blocks)


def test_bounding_boxes_are_valid():
    result = extract_pdf(create_test_pdf())

    for word in result.pages[0].words:
        bbox = word.bbox

        assert bbox.x1 >= bbox.x0
        assert bbox.y1 >= bbox.y0


def test_word_offsets_reference_page_text():
    result = extract_pdf(create_test_pdf())

    page = result.pages[0]

    for word in page.words:
        if word.start_char is None:
            continue

        assert word.end_char is not None

        assert page.full_text[word.start_char : word.end_char] == word.text


def test_page_dimensions_are_correct():
    result = extract_pdf(create_test_pdf())

    dimensions = result.pages[0].dimensions

    assert dimensions.width == pytest.approx(595)
    assert dimensions.height == pytest.approx(842)


def test_empty_content_is_rejected():
    with pytest.raises(ValueError):
        extract_pdf(b"")


def test_rotated_page_coordinates():
    document = pymupdf.open()

    page = document.new_page(
        width=595,
        height=842,
    )

    page.insert_text(
        (72, 100),
        "ROTATED INVOICE",
    )

    page.set_rotation(90)

    content = document.tobytes()
    document.close()

    result = extract_pdf(content)

    extracted_page = result.pages[0]

    assert extracted_page.dimensions.rotation == 90

    assert extracted_page.dimensions.width == pytest.approx(842)
    assert extracted_page.dimensions.height == pytest.approx(595)

    for word in extracted_page.words:
        assert word.bbox.x0 >= 0
        assert word.bbox.y0 >= 0
        assert word.bbox.x1 <= extracted_page.dimensions.width + 0.01
        assert word.bbox.y1 <= extracted_page.dimensions.height + 0.01
