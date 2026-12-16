import pymupdf

from app.processing.extraction_quality import (
    assess_extraction_quality,
)
from app.processing.text_alignment import align_word_offsets
from app.schemas.extraction import (
    BoundingBox,
    ExtractedBlock,
    ExtractedPage,
    ExtractedWord,
    PageDimensions,
    PDFExtractionResult,
)

COORDINATE_SYSTEM = "pymupdf_rotated_page_top_left_points"


def transform_bbox(
    bbox: tuple | list,
    rotation_matrix: pymupdf.Matrix,
) -> BoundingBox:
    """
    Transform an unrotated PyMuPDF bounding box into
    displayed page coordinates.

    Coordinates are expressed in PDF points.
    """

    rect = pymupdf.Rect(bbox) * rotation_matrix

    return BoundingBox(
        x0=round(rect.x0, 4),
        y0=round(rect.y0, 4),
        x1=round(rect.x1, 4),
        y1=round(rect.y1, 4),
    )


# def align_word_offsets(
#     full_text: str,
#     words: list[ExtractedWord],
# ) -> None:
#     """
#     Assign best-effort character offsets within page text.

#     These offsets are useful for text alignment, but word
#     bounding boxes remain the primary visual evidence.
#     """

#     cursor = 0

#     for word in words:
#         position = full_text.find(word.text, cursor)

#         if position == -1:
#             continue

#         word.start_char = position
#         word.end_char = position + len(word.text)

#         cursor = word.end_char


def extract_page(
    page: pymupdf.Page,
    page_number: int,
) -> ExtractedPage:
    """Extract text, blocks, words and coordinates from one page."""

    # Page text in reading order.
    full_text = page.get_text(
        "text",
        sort=True,
    )

    rotation_matrix = page.rotation_matrix

    # Page-level dimensions after rotation.
    page_rect = page.rect

    dimensions = PageDimensions(
        width=round(page_rect.width, 4),
        height=round(page_rect.height, 4),
        rotation=page.rotation,
    )

    # Word-level extraction.
    raw_words = page.get_text(
        "words",
        sort=True,
    )

    extracted_words = []

    for item in raw_words:
        (
            x0,
            y0,
            x1,
            y1,
            word_text,
            block_number,
            line_number,
            word_number,
        ) = item[:8]

        if not word_text.strip():
            continue

        extracted_words.append(
            ExtractedWord(
                text=word_text,
                bbox=transform_bbox(
                    (x0, y0, x1, y1),
                    rotation_matrix,
                ),
                block_number=block_number,
                line_number=line_number,
                word_number=word_number,
            )
        )

    # Structured block extraction.
    raw_dict = page.get_text(
        "dict",
        sort=True,
    )

    extracted_blocks = []

    for index, block in enumerate(raw_dict["blocks"]):
        # Type 1 represents image blocks.
        # Day 4 focuses on text blocks.
        if block.get("type") != 0:
            continue

        block_number = block.get("number", index)

        block_text_parts = []

        for line in block.get("lines", []):
            for span in line.get("spans", []):
                block_text_parts.append(span.get("text", ""))

            block_text_parts.append("\n")

        block_text = "".join(block_text_parts).strip()

        if not block_text:
            continue

        block_words = [
            word for word in extracted_words if word.block_number == block_number
        ]

        extracted_blocks.append(
            ExtractedBlock(
                text=block_text,
                bbox=transform_bbox(
                    block["bbox"],
                    rotation_matrix,
                ),
                block_number=block_number,
                block_type=block["type"],
                words=block_words,
            )
        )

    # Best-effort alignment to page text.
    align_word_offsets(
        full_text,
        extracted_words,
    )

    quality = assess_extraction_quality(full_text)

    return ExtractedPage(
        page_number=page_number,
        dimensions=dimensions,
        full_text=full_text,
        blocks=extracted_blocks,
        words=extracted_words,
        quality=quality,
        coordinate_system=COORDINATE_SYSTEM,
    )


def extract_pdf(content: bytes) -> PDFExtractionResult:
    """Extract all pages using digital PDF text extraction."""

    if not content:
        raise ValueError("PDF content cannot be empty.")

    document = None

    try:
        document = pymupdf.open(
            stream=content,
            filetype="pdf",
        )

        if document.needs_pass:
            raise ValueError("Password-protected PDFs are unsupported.")

        pages = [extract_page(page, index + 1) for index, page in enumerate(document)]

        return PDFExtractionResult(
            total_pages=len(pages),
            extraction_method="digital_pdf",
            pages=pages,
        )

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError("Unable to extract text from the PDF.") from exc

    finally:
        if document is not None:
            document.close()
