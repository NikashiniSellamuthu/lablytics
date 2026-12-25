# API Overview (`/api/v1`)

Interactive OpenAPI documentation is served automatically at `/docs` (Swagger UI) and `/redoc`.

| Area | Method & Path | Access | Notes |
| --- | --- | --- | --- |
| Health | `GET /health` | Public | Includes disclaimer |
| Auth | `POST /api/v1/auth/register` | Public | Creates `USER` account |
| Auth | `POST /api/v1/auth/login` | Public | Rate-limited + account lockout |
| Auth | `POST /api/v1/auth/refresh` | Public | Rotating refresh token |
| Auth | `POST /api/v1/auth/logout` | Public | Revokes refresh token |
| Profile | `GET /api/v1/me` | User/Admin | Own profile |
| Profile | `PATCH /api/v1/me/preferences` | User/Admin | Language (`en`/`ta`), display name |
| Profile | `POST /api/v1/me/change-password` | User/Admin | Verifies current password |
| Export | `GET /api/v1/me/export/csv` | User/Admin | Verified results CSV with disclaimer |
| Reports | `POST /api/v1/reports` | User/Admin | Multipart upload; validates ext, MIME, magic bytes, size, pages, PDF password |
| Reports | `GET /api/v1/reports` | User/Admin | Own reports only, searchable & filterable |
| Reports | `GET /api/v1/reports/{id}` | Owner | Detailed results + printed-range status + disclaimer |
| Reports | `GET /api/v1/reports/{id}/file` | Owner | Streams decrypted page preview PNG/image (`no-store`) |
| Reports | `GET /api/v1/reports/{id}/export/pdf` | Owner | Summary PDF with disclaimer |
| Reports | `DELETE /api/v1/reports/{id}` | Owner | Cascades DB + disk deletion |
| Extraction | `GET /api/v1/reports/{id}/extraction` | Owner | Raw extracted rows + confidence + quality metrics |
| Extraction | `PUT /api/v1/reports/{id}/extraction/verify` | Owner | Confirms verified rows; preserves raw OCR snapshot |
| Trends | `GET /api/v1/results/tests` | User/Admin | Canonical tests in confirmed reports |
| Trends | `GET /api/v1/results/trends?test={name}` | User/Admin | Min 2 reports, gaps preserved, statistical outlier flags |
| Admin | `GET /api/v1/admin/stats` | Admin | Aggregated counts & rates only |
| Admin | `GET /api/v1/admin/users` | Admin | List/search users |
| Admin | `PATCH /api/v1/admin/users/{id}` | Admin | Activate/deactivate or change role |
| Admin | `POST /api/v1/admin/users/{id}/reset-password` | Admin | Audited password reset |
| Admin | `GET /api/v1/admin/uploads` | Admin | Metadata only (no report content) |
| Admin | `POST /api/v1/admin/uploads/{id}/content-access` | Admin | Reason-required, audit-logged break-glass view |
| Admin | `GET /api/v1/admin/parsers` | Admin | Parsers, versions, synonyms, change history |
| Admin | `POST /api/v1/admin/parsers/{code}/version` | Admin | Bump parser version |
| Admin | `POST /api/v1/admin/parsers/tests/{id}/synonyms` | Admin | Add synonym (audited) |
| Admin | `DELETE /api/v1/admin/parsers/synonyms/{id}` | Admin | Remove synonym (audited) |
| Admin | `GET /api/v1/admin/models` | Admin | Model metadata + `ml/model_card.md` |
| Admin | `POST /api/v1/admin/models/retrain` | Admin | Retrains synthetic cohort demo model |
| Admin | `GET /api/v1/admin/audit-logs` | Admin | Read-only filterable log |
| Admin | `GET /api/v1/admin/audit-logs/export` | Admin | CSV export |
| Admin | `GET /api/v1/admin/settings` | Admin | System settings |
| Admin | `PUT /api/v1/admin/settings/{key}` | Admin | Update limits/thresholds |
