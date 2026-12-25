# LABLYTICS — Lab Report Understanding & Tracking Platform

> **Important Safety Disclaimer:** LABLYTICS only helps you read and track values printed on your lab report. It does not diagnose conditions or recommend treatment. Please consult a qualified doctor for interpretation.

LABLYTICS is a full-stack, privacy-focused web application that lets users upload laboratory reports (PDF, PNG, JPG/JPEG), extract test values using text-layer parsing and OCR, verify every value side-by-side before saving, and track values over time with printed reference bands and statistical-only outlier flags.

## Monorepo Structure

```
lablytics/
├── backend/       # FastAPI, SQLAlchemy 2.x, Alembic, OCR, parsers, pytest suite
├── frontend/      # React + Vite + TypeScript + Tailwind + Recharts + Vitest + Playwright
├── ml/            # IsolationForest statistical outlier module, synthetic trainer, model card
├── scripts/       # Synthetic report generator & pre-commit safety guard
├── docs/          # Architecture, privacy notes, API overview, checklists
└── docker-compose.yml
```

## Quick Start with Docker Compose (Recommended)

```bash
cp .env.example .env
# Edit .env to set strong JWT_SECRET_KEY, FILE_ENCRYPTION_KEY, FIELD_ENCRYPTION_KEY,
# POSTGRES_PASSWORD, SEED_ADMIN_EMAIL/PASSWORD, and SEED_USER_EMAIL/PASSWORD.
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API & Swagger UI: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432` (do NOT expose publicly in production)
- Redis: `localhost:6379` (do NOT expose publicly in production)

### HTTPS / Production Notes
Place a TLS-terminating reverse proxy (Caddy, Nginx, or Traefik) in front of `frontend` and `backend` using TLS 1.2+/1.3 certificates (e.g., Let's Encrypt), configure `MALWARE_SCANNER=clamav`, and set `ENVIRONMENT=production` so missing encryption keys fail fast at startup.

## Local Development Setup (Windows, macOS, Linux)

### 1. Install Tesseract OCR
- **Windows:** Install from the UB-Mannheim Tesseract installer (`https://github.com/UB-Mannheim/tesseract/wiki`). Add `C:\Program Files\Tesseract-OCR` to `PATH` or set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `.env`.
- **macOS (Homebrew):** `brew install tesseract`
- **Linux (Debian/Ubuntu):** `sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng libgl1`

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 4. Generate Synthetic Test Fixtures & Train Demo ML Cohort Model
```bash
python scripts/generate_synthetic_reports.py
python ml/train_synthetic_cohort.py
```
Every generated file carries the visible watermark **`SYNTHETIC - NOT A REAL REPORT`**.

### 5. Pre-Commit Safety Check
```bash
pip install pre-commit
pre-commit install
```
`scripts/check_no_uploads.py` blocks committing any file inside `uploads/` or any PDF/image outside `tests/fixtures/synthetic/`.

## Running Tests
- **Backend (pytest):**
  ```bash
  cd backend && pytest
  ```
- **Frontend unit tests (Vitest + RTL):**
  ```bash
  cd frontend && npm test
  ```
- **End-to-End (Playwright):**
  ```bash
  cd frontend && npx playwright install && npm run test:e2e
  ```

## Key Design Constraints & Trade-offs
1. **No global medical reference ranges:** Every comparison strictly uses the bounds printed on the uploaded report. If a range is missing, the UI shows *"Reference range not provided on this report"* instead of falling back to an assumed range.
2. **Mandatory manual verification:** OCR results never enter trend charts until the user confirms them on the side-by-side verification screen. Both raw OCR output and the verified version are stored separately.
3. **PDF password privacy vs background queue:** Password-protected PDFs are processed synchronously in memory so the password is never serialized to Redis/Celery or stored on disk.
4. **Statistical-only ML:** The `IsolationForest` module (`ml/outlier_detector.py`) is a **demonstration only** and requires clinical validation before any real use. See [ml/model_card.md](ml/model_card.md).
5. **Tamil i18n placeholder:** The i18n provider supports `en` (default) and `ta` (Tamil placeholder translations ready for native review).
