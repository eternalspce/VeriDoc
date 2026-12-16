import fitz

from app.processing.ocr_extractor import extract_page_with_ocr
from app.processing.pdf_extractor import extract_page
from app.schemas.extraction import PDFExtractionResult


def extract_pdf_hybrid(
    content: bytes,
    ocr_dpi: int = 300,
) -> PDFExtractionResult:
    if not content:
        raise ValueError("PDF content cannot be empty.")

    document = None

    try:
        document = fitz.open(
            stream=content,
            filetype="pdf",
        )

        if document.needs_pass:
            raise ValueError("Password-protected PDFs are unsupported.")

        pages = []

        for index, pdf_page in enumerate(document):
            page_number = index + 1

            digital_page = extract_page(
                pdf_page,
                page_number,
            )

            if digital_page.quality.quality_status == "good":
                pages.append(digital_page)
                continue

            ocr_page = extract_page_with_ocr(
                pdf_page,
                page_number,
                dpi=ocr_dpi,
            )

            ocr_page.digital_extraction_quality = digital_page.quality

            pages.append(ocr_page)

        method = (
            "hybrid"
            if any(page.extraction_method == "ocr" for page in pages)
            else "digital_pdf"
        )

        return PDFExtractionResult(
            total_pages=len(pages),
            extraction_method=method,
            pages=pages,
        )

    except ValueError:
        raise

    except Exception as exc:
        raise ValueError("Unable to complete hybrid PDF extraction.") from exc

    finally:
        if document is not None:
            document.close()
