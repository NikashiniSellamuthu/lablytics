"""Unit tests for file validation, magic bytes, extension checks, and size limits."""
import pytest

from app.services.file_validation import (
    FileValidationError,
    detect_magic_type,
    validate_uploaded_file,
)


def test_detect_magic_type_recognizes_pdf_png_jpg():
    assert detect_magic_type(b"%PDF-1.4 rest") == "pdf"
    assert detect_magic_type(b"\x89PNG\r\n\x1a\nrest") == "png"
    assert detect_magic_type(b"\xff\xd8\xff\xe0rest") == "jpg"
    assert detect_magic_type(b"MZexecutable") is None


def test_rejects_disallowed_extension():
    with pytest.raises(FileValidationError) as exc:
        validate_uploaded_file(filename="report.docx", content_type="application/msword", data=b"abc")
    assert exc.value.code == "UNSUPPORTED_EXTENSION"


def test_rejects_spoofed_extension_magic_mismatch():
    # Executable disguised as .pdf
    with pytest.raises(FileValidationError) as exc:
        validate_uploaded_file(
            filename="fake.pdf",
            content_type="application/pdf",
            data=b"MZ\x90\x00not a pdf",
        )
    assert exc.value.code == "INVALID_MAGIC_BYTES"


def test_rejects_extension_vs_real_format_mismatch():
    # PNG bytes renamed to .pdf
    with pytest.raises(FileValidationError) as exc:
        validate_uploaded_file(
            filename="renamed.pdf",
            content_type="application/pdf",
            data=b"\x89PNG\r\n\x1a\nfake",
        )
    assert exc.value.code == "EXTENSION_MISMATCH"


def test_rejects_empty_file():
    with pytest.raises(FileValidationError) as exc:
        validate_uploaded_file(filename="empty.pdf", content_type="application/pdf", data=b"")
    assert exc.value.code == "EMPTY_FILE"


def test_rejects_file_exceeding_max_size():
    oversized = b"%PDF-1.4 " + b"0" * (1024 * 1024)
    with pytest.raises(FileValidationError) as exc:
        validate_uploaded_file(
            filename="big.pdf",
            content_type="application/pdf",
            data=oversized,
            max_size_bytes=512 * 1024,
        )
    assert exc.value.code == "FILE_TOO_LARGE"
