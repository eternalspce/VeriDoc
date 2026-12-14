# VeriDoc synthetic invoice fixtures

All names, addresses, GSTIN-like identifiers, invoice numbers and transactions in these PDFs are fictional.
These are test fixtures only and must not be used as real tax invoices.

Files:
- sample_invoice_digital.pdf: text-based PDF for digital text extraction.
- sample_invoice_scanned.pdf: rasterized image-only PDF for OCR fallback.
- sample_invoice_missing_fields.pdf: text-based PDF with intentionally missing GSTIN/place-of-supply fields.
- sample_invoice_scanned_source.pdf: original text-based source used to create the scanned fixture.

Suggested tests:
1. Upload each PDF to the private Supabase bucket.
2. Confirm digital extraction works for the digital and missing-fields fixtures.
3. Confirm OCR fallback is used for the scanned fixture.
4. Confirm missing-field validation flags absent seller/buyer GSTIN and place of supply.
5. Confirm duplicate detection by uploading the same bytes twice under the same owner.

Note: The GSTIN-like strings are synthetic and are not verified identifiers.
