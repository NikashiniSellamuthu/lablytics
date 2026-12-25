# LABLYTICS Architecture Overview

## High-Level Components
1. **Frontend (`/frontend`)**: React + Vite + TypeScript + Tailwind CSS + Recharts + React Hook Form + Zod. Provides two role-separated portals: User Portal and Admin Portal. Includes EN/TA i18n scaffolding and WCAG 2.1 AA focus/semantic patterns.
2. **Backend API (`/backend`)**: FastAPI versioned under `/api/v1`, SQLAlchemy 2.x, Alembic migrations, Pydantic v2, Argon2 password hashing, JWT access + rotating refresh tokens, login rate limiting and lockout.
3. **Database (PostgreSQL)**: Stores users, roles, encrypted identifiers/values (`Fernet` via SQLAlchemy `TypeDecorator`), upload metadata, immutable `extraction_runs`, verified `report_results`, `canonical_tests`, `test_synonyms`, `synonym_change_history`, `unit_conversions`, `audit_logs`, `ml_models`, and `system_settings`.
4. **Encrypted File Storage**: Random UUID `.enc` files encrypted with Fernet and stored **outside** the web root (`UPLOAD_STORAGE_DIR`). Deletion cascades to disk files.
5. **OCR & Parser Pipeline**:
   - Step A: PyMuPDF text layer + `pdfplumber` tables.
   - Step B: OpenCV pre-processing (grayscale, denoise, deskew, adaptive threshold, Laplacian blur heuristic, low-res detection) + Tesseract OCR (`pytesseract`).
   - Step C: Plugin parsers (`CBC`, `KFT`, `LFT`, `LIPID`) backed by versioned YAML synonym dictionaries plus a `GENERIC` manual-entry fallback.
6. **Background Jobs**: Celery + Redis worker (`USE_CELERY=true`) with automatic `BackgroundTasks` fallback for local setups. Note: PDF passwords are **never** placed onto the broker queue or persisted anywhere.
7. **Statistical Outlier Module (`/ml`)**: Per-user, per-test `IsolationForest` requiring minimum 5 confirmed reports; optional cohort demo model trained strictly on synthetic data.

## Safety Boundary
Every analysis API response, UI screen, CSV export, and PDF export enforces the non-diagnostic disclaimer and prohibits disease/treatment/medication wording.
