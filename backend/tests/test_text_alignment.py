from app.processing.text_alignment import align_word_offsets
from app.schemas.extraction import BoundingBox, ExtractedWord


def create_word(text: str) -> ExtractedWord:
    return ExtractedWord(
        text=text,
        bbox=BoundingBox(
            x0=0,
            y0=0,
            x1=10,
            y1=10,
        ),
        block_number=0,
        line_number=0,
        word_number=0,
        start_char=999,
        end_char=1000,
    )


def test_aligns_words_in_sequence():
    text = "Invoice Number: INV-2026-001"

    words = [
        create_word("Invoice"),
        create_word("Number:"),
        create_word("INV-2026-001"),
    ]

    aligned = align_word_offsets(text, words)

    assert aligned == 3

    for word in words:
        assert text[word.start_char : word.end_char] == word.text


def test_aligns_repeated_words_sequentially():
    text = "Total Amount Total Amount"

    words = [
        create_word("Total"),
        create_word("Amount"),
        create_word("Total"),
        create_word("Amount"),
    ]

    aligned = align_word_offsets(text, words)

    assert aligned == 4

    assert words[0].start_char == 0
    assert words[2].start_char == 13


def test_does_not_match_inside_another_word():
    text = "Invoice Number"

    words = [
        create_word("in"),
        create_word("Number"),
    ]

    aligned = align_word_offsets(text, words)

    assert aligned == 1
    assert words[0].start_char is None
    assert words[1].start_char == 8


def test_unmatched_word_keeps_none_offsets():
    text = "Invoice Number"

    words = [
        create_word("Invoice"),
        create_word("Missing"),
        create_word("Number"),
    ]

    aligned = align_word_offsets(text, words)

    assert aligned == 2

    assert words[0].start_char == 0
    assert words[1].start_char is None
    assert words[1].end_char is None
    assert words[2].start_char == 8


def test_offsets_are_reset_before_alignment():
    text = "Invoice"

    words = [
        create_word("Missing"),
    ]

    aligned = align_word_offsets(text, words)

    assert aligned == 0
    assert words[0].start_char is None
    assert words[0].end_char is None


def test_empty_word_is_not_aligned():
    words = [
        create_word(""),
    ]

    aligned = align_word_offsets("", words)

    assert aligned == 0
    assert words[0].start_char is None
