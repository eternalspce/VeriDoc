from app.schemas.evidence import (
    EvidenceCandidate,
    EvidenceSelection,
)
from app.schemas.extraction import (
    BoundingBox,
    ExtractedPage,
)


def _normalize_text(value: str) -> str:
    """Normalize whitespace and case without changing punctuation."""
    return " ".join(value.split()).casefold()


def select_evidence(
    page: ExtractedPage,
    target_text: str,
) -> EvidenceSelection:
    """
    Find exact, contiguous word-level evidence for a field value.

    Matching is case-insensitive and whitespace-insensitive.
    Punctuation and token order must remain identical.

    Multiple matches are returned as ambiguous. This function
    deliberately does not choose the first occurrence.
    """

    if not target_text or not target_text.strip():
        raise ValueError("Target text cannot be empty.")

    target_tokens = target_text.split()
    target_token_count = len(target_tokens)

    if not target_tokens:
        raise ValueError("Target text must contain at least one token.")

    normalized_target_tokens = [token.casefold() for token in target_tokens]

    candidates: list[EvidenceCandidate] = []
    seen_spans: set[tuple[int, int]] = set()

    words = page.words

    for start_index in range(len(words) - target_token_count + 1):
        matched_words = words[start_index : start_index + target_token_count]

        # Every token must match in sequence.
        if [word.text.casefold() for word in matched_words] != normalized_target_tokens:
            continue

        # Every word must have reliable character offsets.
        if any(
            word.start_char is None or word.end_char is None for word in matched_words
        ):
            continue

        start_char = matched_words[0].start_char
        end_char = matched_words[-1].end_char

        if start_char is None or end_char is None:
            continue

        if start_char < 0 or end_char > len(page.full_text):
            continue

        if end_char <= start_char:
            continue

        # Ensure the selected words correspond to the actual
        # page-text span, not merely a matching word sequence.
        source_text = page.full_text[start_char:end_char]

        if _normalize_text(source_text) != _normalize_text(target_text):
            continue

        span = (start_char, end_char)

        if span in seen_spans:
            continue

        seen_spans.add(span)

        bbox = BoundingBox(
            x0=min(word.bbox.x0 for word in matched_words),
            y0=min(word.bbox.y0 for word in matched_words),
            x1=max(word.bbox.x1 for word in matched_words),
            y1=max(word.bbox.y1 for word in matched_words),
        )

        candidates.append(
            EvidenceCandidate(
                page_number=page.page_number,
                source_text=source_text,
                bbox=bbox,
                start_char=start_char,
                end_char=end_char,
                coordinate_system=page.coordinate_system,
                extraction_method=page.extraction_method,
            )
        )

    if not candidates:
        status = "not_found"
    elif len(candidates) == 1:
        status = "found"
    else:
        status = "ambiguous"

    return EvidenceSelection(
        status=status,
        candidates=candidates,
    )


def select_evidence_across_pages(
    pages: list[ExtractedPage],
    target_text: str,
) -> EvidenceSelection:
    """
    Find exact evidence across multiple pages.

    Returns:
    - found: exactly one candidate across all pages
    - ambiguous: multiple candidates across all pages
    - not_found: no candidates

    Does not automatically choose the first match.
    """

    if not target_text or not target_text.strip():
        raise ValueError("Target text cannot be empty.")

    candidates: list[EvidenceCandidate] = []
    seen_spans: set[tuple[int, int, int]] = set()

    for page in pages:
        result = select_evidence(page, target_text)

        for candidate in result.candidates:
            span = (
                candidate.page_number,
                candidate.start_char,
                candidate.end_char,
            )

            if span in seen_spans:
                continue

            seen_spans.add(span)
            candidates.append(candidate)

    if not candidates:
        status = "not_found"
    elif len(candidates) == 1:
        status = "found"
    else:
        status = "ambiguous"

    return EvidenceSelection(
        status=status,
        candidates=candidates,
    )
