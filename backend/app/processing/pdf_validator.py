import pymupdf


class InvalidPDFError(Exception):
    """Raised when an uploaded file is not a valid PDF."""


def validate_pdf(content: bytes, max_pages: int) -> int:
    """
    Validate PDF structure and return its page count.

    This function does not extract invoice information.
    """

    if not content:
        raise InvalidPDFError("Uploaded file is empty.")

    # PDF headers should occur near the beginning.
    if b"%PDF-" not in content[:1024]:
        raise InvalidPDFError("File does not have a valid PDF header.")

    try:
        document = pymupdf.open(
            stream=content,
            filetype="pdf",
        )

        try:
            if document.needs_pass:
                raise InvalidPDFError("Password-protected PDFs are not supported.")

            page_count = document.page_count

            if page_count == 0:
                raise InvalidPDFError("PDF must contain at least one page.")

            if page_count > max_pages:
                raise InvalidPDFError(f"PDF exceeds the maximum of {max_pages} pages.")

            # Force page access to detect certain malformed PDFs.
            for page in document:
                _ = page.rect

            return page_count

        finally:
            document.close()

    except InvalidPDFError:
        raise

    except Exception as exc:
        raise InvalidPDFError("Uploaded document is corrupted or unreadable.") from exc
