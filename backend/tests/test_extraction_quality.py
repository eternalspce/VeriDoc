from app.processing.extraction_quality import (
    assess_extraction_quality,
)


def test_good_text_quality():
    result = assess_extraction_quality("Invoice Number INV-001 Total Amount 11800.00")

    assert result.quality_status == "good"
    assert result.has_extractable_text is True
    assert result.requires_ocr is False


def test_empty_text_requires_ocr():
    result = assess_extraction_quality("")

    assert result.quality_status == "empty"
    assert result.requires_ocr is True


def test_whitespace_requires_ocr():
    result = assess_extraction_quality("     \n   ")

    assert result.requires_ocr is True


def test_short_text_requires_ocr():
    result = assess_extraction_quality("ABC")

    assert result.requires_ocr is True


def test_replacement_characters_reduce_quality():
    result = assess_extraction_quality("Invoice Number " + "\ufffd" * 10)

    assert result.quality_status == "low"


def test_quality_metrics_are_bounded():
    result = assess_extraction_quality("Invoice Number INV-001")

    assert 0 <= result.alphanumeric_ratio <= 1
    assert 0 <= result.replacement_character_ratio <= 1
