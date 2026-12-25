"""Strict lab report file validation:
- extension allow-list
- MIME type allow-list
- magic-byte inspection (never trust file extension alone)
- size and page count limits
- corruption / malformed checks
- password-protected PDF detection (never attempts to crack passwords)
"""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Optional

from app.core.config import get_settings
from app.core.constants import ALLOWED_MIME_TYPES

PDF_MAGIC = b"%PDF-"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


class FileValidationError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass
class ValidatedFileInfo:
    extension: str
    mime_type: str
    size_bytes: int
    page_count: int
    is_password_protected: bool = False


def detect_magic_type(data: bytes) -> Optional[str]:
    """Identify true file type strictly from leading magic bytes."""
    if data.startswith(PDF_MAGIC):
        return "pdf"
    if data.startswith(PNG_MAGIC):
        return "png"
    if data.startswith(JPEG_MAGIC):
        return "jpg"
    return None


def validate_uploaded_file(
    *,
    filename: str,
    content_type: Optional[str],
    data: bytes,
    pdf_password: Optional[str] = None,
    max_size_bytes: Optional[int] = None,
    max_pages: Optional[int] = None,
    allowed_extensions: Optional[list[str]] = None,
) -> ValidatedFileInfo:
    """Validate uploaded bytes thoroughly before encrypting and persisting."""
    settings = get_settings()
    max_bytes = max_size_bytes or settings.max_upload_size_bytes
    max_pdf_pages = max_pages or settings.MAX_PDF_PAGES
    allowed_exts = [e.lower().lstrip(".") for e in (allowed_extensions or settings.allowed_extensions_list)]

    if not filename:
        raise FileValidationError("MISSING_FILENAME", "Please select a lab report file to upload.")

    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in allowed_exts:
        raise FileValidationError(
            "UNSUPPORTED_EXTENSION",
            f"Unsupported file format '.{ext}'. Only PDF, PNG, and JPG/JPEG lab reports are accepted.",
            status_code=415,
        )

    mime = (content_type or "").lower().split(";", 1)[0].strip()
    if mime and mime not in ALLOWED_MIME_TYPES and mime != "application/octet-stream":
        raise FileValidationError(
            "UNSUPPORTED_MIME",
            f"Unsupported content type '{mime}'. Only PDF, PNG, and JPG/JPEG files are allowed.",
            status_code=415,
        )

    size_bytes = len(data)
    if size_bytes == 0:
        raise FileValidationError("EMPTY_FILE", "The uploaded file is empty.")
    if size_bytes > max_bytes:
        max_mb = round(max_bytes / (1024 * 1024), 1)
        raise FileValidationError(
            "FILE_TOO_LARGE",
            f"File exceeds the maximum allowed size of {max_mb} MB.",
            status_code=413,
        )

    magic_type = detect_magic_type(data)
    if magic_type is None:
        raise FileValidationError(
            "INVALID_MAGIC_BYTES",
            "The file contents do not match a valid PDF, PNG, or JPEG lab report.",
            status_code=415,
        )

    normalized_ext = "jpg" if ext == "jpeg" else ext
    if magic_type != normalized_ext:
        raise FileValidationError(
            "EXTENSION_MISMATCH",
            "The file extension does not match its actual file format. Please upload an unmodified PDF, PNG, or JPG report.",
            status_code=400,
        )

    if magic_type == "pdf":
        return _validate_pdf(data, ext, pdf_password=pdf_password, max_pages=max_pdf_pages)
    return _validate_image(data, ext, magic_type)


def _validate_pdf(
    data: bytes,
    ext: str,
    *,
    pdf_password: Optional[str],
    max_pages: int,
) -> ValidatedFileInfo:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        # Minimal structural fallback if PyMuPDF is missing in a constrained test env
        if b"%%EOF" not in data[-2048:]:
            raise FileValidationError("CORRUPT_PDF", "The uploaded PDF appears incomplete or corrupted.")
        if b"/Encrypt" in data:
            if not pdf_password:
                return ValidatedFileInfo(
                    extension=ext,
                    mime_type="application/pdf",
                    size_bytes=len(data),
                    page_count=0,
                    is_password_protected=True,
                )
        return ValidatedFileInfo(
            extension=ext,
            mime_type="application/pdf",
            size_bytes=len(data),
            page_count=1,
            is_password_protected=False,
        )

    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise FileValidationError(
            "CORRUPT_PDF",
            "The uploaded PDF could not be opened. It may be corrupted or malformed.",
        ) from exc

    try:
        if doc.needs_pass:
            # Never attempt to crack or bypass PDF passwords.
            if not pdf_password:
                return ValidatedFileInfo(
                    extension=ext,
                    mime_type="application/pdf",
                    size_bytes=len(data),
                    page_count=0,
                    is_password_protected=True,
                )
            auth_ok = doc.authenticate(pdf_password)
            if auth_ok == 0:
                raise FileValidationError(
                    "INVALID_PDF_PASSWORD",
                    "The password provided could not unlock this PDF. Please check and try again.",
                    status_code=422,
                )
        page_count = doc.page_count
        if page_count <= 0:
            raise FileValidationError("EMPTY_PDF", "The uploaded PDF contains no pages.")
        if page_count > max_pages:
            raise FileValidationError(
                "TOO_MANY_PAGES",
                f"This PDF has {page_count} pages, which exceeds the limit of {max_pages} pages.",
                status_code=413,
            )
        return ValidatedFileInfo(
            extension=ext,
            mime_type="application/pdf",
            size_bytes=len(data),
            page_count=page_count,
            is_password_protected=False,
        )
    finally:
        doc.close()


def _validate_image(data: bytes, ext: str, magic_type: str) -> ValidatedFileInfo:
    try:
        from PIL import Image

        with Image.open(BytesIO(data)) as img:
            img.verify()
        with Image.open(BytesIO(data)) as img:
            width, height = img.size
            if width <= 0 or height <= 0:
                raise FileValidationError("CORRUPT_IMAGE", "The uploaded image has invalid dimensions.")
    except FileValidationError:
        raise
    except Exception as exc:
        raise FileValidationError(
            "CORRUPT_IMAGE",
            "The uploaded image appears corrupted or unreadable.",
        ) from exc

    mime = "image/png" if magic_type == "png" else "image/jpeg"
    return ValidatedFileInfo(
        extension=ext,
        mime_type=mime,
        size_bytes=len(data),
        page_count=1,
        is_password_protected=False,
    )
