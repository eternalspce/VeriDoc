from app.schemas.extraction import ExtractedWord


def align_word_offsets(
    full_text: str,
    words: list[ExtractedWord],
) -> None:
    cursor = 0

    for word in words:
        position = full_text.find(word.text, cursor)

        if position == -1:
            continue

        word.start_char = position
        word.end_char = position + len(word.text)

        cursor = word.end_char
