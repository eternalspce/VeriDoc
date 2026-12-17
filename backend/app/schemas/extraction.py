from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float


class ExtractedWord(BaseModel):
    text: str
    bbox: BoundingBox
    block_number: int
    line_number: int
    paragraph_number: int | None = None
    word_number: int
    start_char: int | None = None
    end_char: int | None = None
    confidence: float | None = None



class ExtractedLine(BaseModel):
    text: str
    bbox: BoundingBox

    block_number: int
    paragraph_number: int | None = None
    line_number: int

    words: list[ExtractedWord] = Field(
        default_factory=list
    )


class ExtractedBlock(BaseModel):
    text: str
    bbox: BoundingBox

    block_number: int
    block_type: int

    lines: list[ExtractedLine] = Field(
        default_factory=list
    )

    words: list[ExtractedWord] = Field(
        default_factory=list
    )


class PageDimensions(BaseModel):
    width: float
    height: float

    rotation: int


class ExtractionQuality(BaseModel):
    character_count: int
    word_count: int

    alphanumeric_ratio: float
    replacement_character_ratio: float

    has_extractable_text: bool
    requires_ocr: bool

    quality_status: Literal[
        "good",
        "low",
        "empty",
    ]


class ExtractedPage(BaseModel):
    page_number: int
    dimensions: PageDimensions
    full_text: str
    blocks: list[ExtractedBlock]
    words: list[ExtractedWord]
    quality: ExtractionQuality
    digital_extraction_quality: ExtractionQuality | None = None
    extraction_method: Literal[
        "digital_pdf",
        "ocr",
    ] = "digital_pdf"

    coordinate_system: str = "pymupdf_rotated_page_top_left_points"


class PDFExtractionResult(BaseModel):
    total_pages: int

    extraction_method: Literal[
        "digital_pdf",
        "hybrid",
    ]

    pages: list[ExtractedPage]


class ExtractionRunResponse(BaseModel):
    document_id: UUID
    processing_run_id: UUID

    status: str

    total_pages: int
    extracted_pages: int
    ocr_required_pages: int
