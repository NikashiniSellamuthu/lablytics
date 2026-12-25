#!/usr/bin/env python3
"""Pre-commit guard blocking files in uploads/ or PDF/image files outside
tests/fixtures/synthetic/ (or backend/tests/fixtures/synthetic/).
"""
from pathlib import Path
import sys

MEDIA_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
ALLOWED_PREFIXES = (
    "tests/fixtures/synthetic/",
    "backend/tests/fixtures/synthetic/",
    "docs/assets/",
)
BLOCKED_SEGMENTS = ("/uploads/", "\\uploads\\", "encrypted_uploads")


def is_blocked(filepath: str) -> tuple[bool, str]:
    normalized = filepath.replace("\\", "/").lstrip("./")
    lower = normalized.lower()

    if lower.startswith("uploads/") or any(seg in f"/{lower}" for seg in BLOCKED_SEGMENTS):
        return True, "Files inside uploads/ directories must never be committed."

    ext = Path(normalized).suffix.lower()
    if ext in MEDIA_EXTENSIONS:
        if not any(lower.startswith(prefix) for prefix in ALLOWED_PREFIXES):
            return (
                True,
                f"Media/PDF file '{normalized}' is outside tests/fixtures/synthetic/. "
                "Do not commit real or non-synthetic lab reports.",
            )
    return False, ""


def main(argv: list[str]) -> int:
    violations: list[tuple[str, str]] = []
    for path in argv:
        blocked, reason = is_blocked(path)
        if blocked:
            violations.append((path, reason))

    if violations:
        print("ERROR: Pre-commit check blocked the following files:", file=sys.stderr)
        for path, reason in violations:
            print(f"  - {path}: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
