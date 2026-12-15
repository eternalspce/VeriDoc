from app.schemas.extraction import ExtractionQuality


def assess_extraction_quality(text: str) -> ExtractionQuality:
    """
    Assess whether a page contains useful extractable text.

    These are heuristic signals, not calibrated probabilities.
    """

    non_whitespace = [char for char in text if not char.isspace()]

    character_count = len(non_whitespace)

    words = text.split()
    word_count = len(words)

    alphanumeric_count = sum(char.isalnum() for char in non_whitespace)

    replacement_count = text.count("\ufffd")

    alphanumeric_ratio = (
        alphanumeric_count / character_count if character_count else 0.0
    )

    replacement_ratio = replacement_count / character_count if character_count else 0.0

    has_text = character_count >= 20 and word_count >= 3

    if not has_text:
        quality_status = "empty"

    elif alphanumeric_ratio < 0.5 or replacement_ratio > 0.02:
        quality_status = "low"

    else:
        quality_status = "good"

    return ExtractionQuality(
        character_count=character_count,
        word_count=word_count,
        alphanumeric_ratio=round(alphanumeric_ratio, 5),
        replacement_character_ratio=round(replacement_ratio, 5),
        has_extractable_text=has_text,
        requires_ocr=not has_text,
        quality_status=quality_status,
    )
