from app.schemas.extraction import ExtractedWord


def _is_word_character(char: str) -> bool:
    """Return whether a character belongs to a word."""
    return char.isalnum() or char == "_"


def _has_valid_boundaries(
    text: str,
    start: int,
    end: int,
    word: str,
) -> bool:
    """Prevent matching a word inside a larger token."""

    if start > 0 and _is_word_character(word[0]):
        if _is_word_character(text[start - 1]):
            return False

    if end < len(text) and _is_word_character(word[-1]):
        if _is_word_character(text[end]):
            return False

    return True


def align_word_offsets(
    full_text: str,
    words: list[ExtractedWord],
) -> int:
    """
    Assign sequential character offsets to extracted words.

    Words are aligned in their supplied reading order.
    Unmatched words retain None offsets.

    Returns the number of successfully aligned words.

    Note:
        This is a conservative sequential alignment strategy.
        It does not independently verify visual reading order.
    """

    cursor = 0
    aligned_count = 0

    for word in words:
        word.start_char = None
        word.end_char = None

        if not word.text:
            continue

        search_position = cursor

        while True:
            position = full_text.find(
                word.text,
                search_position,
            )

            if position == -1:
                break

            end_position = position + len(word.text)

            if _has_valid_boundaries(
                full_text,
                position,
                end_position,
                word.text,
            ):
                word.start_char = position
                word.end_char = end_position

                cursor = end_position
                aligned_count += 1
                break

            search_position = position + 1

    return aligned_count
