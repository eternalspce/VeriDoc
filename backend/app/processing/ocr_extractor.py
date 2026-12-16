from collections import defaultdict
from io import BytesIO

import fitz
import pytesseract
from PIL import Image
from pytesseract import Output

from app.core.config import settings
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
)

pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD


def extract_page_with_ocr(
    page: fitz.Page,
    page_number: int,
    dpi: int = 300,
) -> ExtractedPage:
    if dpi < 150 or dpi > 600:
        raise ValueError("OCR DPI must be between 150 and 600.")

    scale = dpi / 72
    pixmap = page.get_pixmap(
        matrix=fitz.Matrix(scale, scale),
        alpha=False,
    )

    with Image.open(BytesIO(pixmap.tobytes("png"))) as source_image:
        image = source_image.convert("RGB")

    try:
        data = pytesseract.image_to_data(
            image,
            output_type=Output.DICT,
            config="--oem 3 --psm 6",
            lang="eng",
        )
    finally:
        image.close()

    # Map rendered image pixels to displayed PDF page points.
    scale_x = page.rect.width / pixmap.width
    scale_y = page.rect.height / pixmap.height

    words: list[ExtractedWord] = []
    line_groups = defaultdict(list)
    block_groups = defaultdict(list)

    for index, raw_text in enumerate(data["text"]):
        text = raw_text.strip()

        try:
            confidence = float(data["conf"][index])
        except (TypeError, ValueError):
            continue

        # Tesseract uses negative confidence for non-word entries.
        if not text or confidence < 0:
            continue

        left = int(data["left"][index])
        top = int(data["top"][index])
        width = int(data["width"][index])
        height = int(data["height"][index])

        bbox = BoundingBox(
            x0=round(left * scale_x, 3),
            y0=round(top * scale_y, 3),
            x1=round((left + width) * scale_x, 3),
            y1=round((top + height) * scale_y, 3),
        )

        block_number = int(data["block_num"][index])
        line_number = int(data["line_num"][index])
        word_number = int(data["word_num"][index])
        paragraph_number = int(data["par_num"][index])

        word = ExtractedWord(
            text=text,
            bbox=bbox,
            block_number=block_number,
            line_number=line_number,
            word_number=word_number,
            confidence=round(confidence, 2),
        )

        words.append(word)

        line_key = (
            block_number,
            paragraph_number,
            line_number,
        )
        line_groups[line_key].append(word)
        block_groups[block_number].append(word)

    # Preserve line ordering when assembling the page text.
    ordered_lines = sorted(
        line_groups.items(),
        key=lambda item: item[0],
    )

    full_text = "\n".join(
        " ".join(word.text for word in line_words) for _, line_words in ordered_lines
    )

    blocks: list[ExtractedBlock] = []

    for block_number, block_words in sorted(block_groups.items()):
        block_bbox = BoundingBox(
            x0=min(w.bbox.x0 for w in block_words),
            y0=min(w.bbox.y0 for w in block_words),
            x1=max(w.bbox.x1 for w in block_words),
            y1=max(w.bbox.y1 for w in block_words),
        )

        block_text = "\n".join(
            " ".join(word.text for word in line_words)
            for (block_id, _, _), line_words in ordered_lines
            if block_id == block_number
        )

        blocks.append(
            ExtractedBlock(
                text=block_text,
                bbox=block_bbox,
                block_number=block_number,
                block_type=0,
                words=block_words,
            )
        )

    align_word_offsets(full_text, words)

    return ExtractedPage(
        page_number=page_number,
        dimensions=PageDimensions(
            width=page.rect.width,
            height=page.rect.height,
            rotation=page.rotation,
        ),
        full_text=full_text,
        blocks=blocks,
        words=words,
        quality=assess_extraction_quality(full_text),
        extraction_method="ocr",
        coordinate_system="pymupdf_rotated_page_top_left_points",
    )


def extract_pdf_with_ocr(
    content: bytes,
    dpi: int = 300,
) -> list[ExtractedPage]:
    if not content:
        raise ValueError("PDF content cannot be empty.")

    document = None

    try:
        document = fitz.open(
            stream=content,
            filetype="pdf",
        )

        if document.needs_pass:
            raise ValueError("Password-protected PDFs are not supported.")

        return [
            extract_page_with_ocr(page, index + 1, dpi)
            for index, page in enumerate(document)
        ]

    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Unable to perform OCR on PDF.") from exc
    finally:
        if document is not None:
            document.close()
