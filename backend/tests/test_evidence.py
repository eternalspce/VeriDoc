import re
import pytest
from app.processing.evidence import (
    select_evidence,
    select_evidence_across_pages,
)
from app.schemas.extraction import (
    BoundingBox,
    ExtractedPage,
    ExtractedWord,
    ExtractionQuality,
    PageDimensions,
)


def create_page(text: str, page_number: int = 1) -> ExtractedPage:
    words = []

    for index, match in enumerate(re.finditer(r"\S+", text)):
        words.append(
            ExtractedWord(
                text=match.group(),
                bbox=BoundingBox(
                    x0=index * 50.0,
                    y0=20.0,
                    x1=index * 50.0 + 40.0,
                    y1=35.0,
                ),
                block_number=0,
                line_number=0,
                word_number=index,
                start_char=match.start(),
                end_char=match.end(),
            )
        )

    return ExtractedPage(
        page_number=page_number,
        dimensions=PageDimensions(
            width=595,
            height=842,
            rotation=0,
        ),
        full_text=text,
        blocks=[],
        words=words,
        quality=ExtractionQuality(
            character_count=len(text),
            word_count=len(words),
            alphanumeric_ratio=1.0,
            replacement_character_ratio=0.0,
            has_extractable_text=True,
            requires_ocr=False,
            quality_status="good",
        ),
        extraction_method="digital_pdf",
    )


def test_select_unique_evidence():
    page = create_page("Invoice Number: INV-2026-001")

    result = select_evidence(
        page,
        "INV-2026-001",
    )

    assert result.status == "found"
    assert len(result.candidates) == 1

    candidate = result.candidates[0]

    assert candidate.source_text == "INV-2026-001"
    assert candidate.page_number == 1
    assert candidate.extraction_method == "digital_pdf"
    assert candidate.start_char < candidate.end_char


def test_select_evidence_is_ambiguous_for_duplicate_values():
    page = create_page("Invoice Number: INV-2026-001\nReference Number: INV-2026-001")

    result = select_evidence(
        page,
        "INV-2026-001",
    )

    assert result.status == "ambiguous"
    assert len(result.candidates) == 2


def test_select_evidence_returns_not_found():
    page = create_page("Invoice Number: INV-2026-001")

    result = select_evidence(
        page,
        "INV-2026-999",
    )

    assert result.status == "not_found"
    assert result.candidates == []


def test_select_evidence_matches_case_insensitively():
    page = create_page("Invoice Number: INV-2026-001")

    result = select_evidence(
        page,
        "inv-2026-001",
    )

    assert result.status == "found"


def test_select_evidence_preserves_coordinates():
    page = create_page("Invoice Number: INV-2026-001")

    result = select_evidence(
        page,
        "INV-2026-001",
    )

    candidate = result.candidates[0]

    assert candidate.bbox.x0 <= candidate.bbox.x1
    assert candidate.bbox.y0 <= candidate.bbox.y1

    assert candidate.coordinate_system == page.coordinate_system


def test_select_evidence_rejects_empty_target():
    page = create_page("Invoice Number: INV-2026-001")

    with pytest.raises(ValueError):
        select_evidence(page, "")


def test_select_evidence_rejects_whitespace_target():
    page = create_page("Invoice Number: INV-2026-001")

    with pytest.raises(ValueError):
        select_evidence(page, "   ")


def test_select_evidence_across_pages_finds_unique_match():
    page_1 = create_page("Vendor: ABC Supplies", page_number=1)
    page_2 = create_page(
        "Invoice Number: INV-2026-001",
        page_number=2,
    )
    page_3 = create_page("Total: 5000", page_number=3)

    result = select_evidence_across_pages(
        [page_1, page_2, page_3],
        "INV-2026-001",
    )

    assert result.status == "found"
    assert len(result.candidates) == 1
    assert result.candidates[0].page_number == 2


def test_select_evidence_across_pages_detects_duplicates():
    page_1 = create_page(
        "Invoice Number: INV-2026-001",
        page_number=1,
    )
    page_2 = create_page(
        "Reference Number: INV-2026-001",
        page_number=2,
    )

    result = select_evidence_across_pages(
        [page_1, page_2],
        "INV-2026-001",
    )

    assert result.status == "ambiguous"
    assert len(result.candidates) == 2
    assert [candidate.page_number for candidate in result.candidates] == [1, 2]


def test_select_evidence_across_pages_returns_not_found():
    pages = [
        create_page("Vendor: ABC Supplies", page_number=1),
        create_page("Total: 5000", page_number=2),
    ]

    result = select_evidence_across_pages(
        pages,
        "INV-2026-001",
    )

    assert result.status == "not_found"
    assert result.candidates == []


def test_select_evidence_across_empty_pages():
    result = select_evidence_across_pages(
        [],
        "INV-2026-001",
    )

    assert result.status == "not_found"
    assert result.candidates == []


def test_select_evidence_across_pages_rejects_empty_target():
    pages = [create_page("Invoice Number: INV-2026-001")]

    with pytest.raises(ValueError):
        select_evidence_across_pages(pages, "   ")
