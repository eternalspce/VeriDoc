from typing import Literal

from pydantic import BaseModel

from app.schemas.extraction import BoundingBox


class EvidenceCandidate(BaseModel):
    page_number: int
    source_text: str
    bbox: BoundingBox
    start_char: int
    end_char: int
    coordinate_system: str
    extraction_method: Literal["digital_pdf", "ocr"]


class EvidenceSelection(BaseModel):
    status: Literal["found", "ambiguous", "not_found"]
    candidates: list[EvidenceCandidate]
