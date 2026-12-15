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
    word_number: int

    start_char: int | None = None
    end_char: int | None = None


class ExtractedBlock(BaseModel):
    text: str
    bbox: BoundingBox

    block_number: int
    block_type: int

    words: list[ExtractedWord] = Field(default_factory=list)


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

    coordinate_system: str = "pymupdf_rotated_page_top_left_points"


class PDFExtractionResult(BaseModel):
    total_pages: int

    extraction_method: Literal["digital_pdf"]

    pages: list[ExtractedPage]


class ExtractionRunResponse(BaseModel):
    document_id: UUID
    processing_run_id: UUID

    status: str

    total_pages: int
    extracted_pages: int
    ocr_required_pages: int
