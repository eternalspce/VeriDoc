import hashlib

from app.services.document_service import (
    calculate_sha256,
    sanitize_filename,
)


def test_sha256_matches_expected_digest():
    content = b"VeriDoc invoice"

    expected = hashlib.sha256(content).hexdigest()

    assert calculate_sha256(content) == expected


def test_same_content_produces_same_hash():
    content = b"same invoice content"

    assert calculate_sha256(content) == calculate_sha256(content)


def test_different_content_produces_different_hash():
    assert calculate_sha256(b"invoice one") != calculate_sha256(b"invoice two")


def test_filename_removes_path_components():
    result = sanitize_filename("../../private/invoice.pdf")

    assert result == "invoice.pdf"


def test_filename_removes_windows_path_components():
    result = sanitize_filename(r"C:\Users\test\invoice.pdf")

    assert result == "invoice.pdf"


def test_filename_handles_missing_value():
    assert sanitize_filename(None) == "document.pdf"


def test_filename_removes_unsafe_characters():
    result = sanitize_filename("my invoice @ 2026.pdf")

    assert result == "my_invoice___2026.pdf"
