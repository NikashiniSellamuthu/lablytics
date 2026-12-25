# Privacy & Data Protection Notes

- **Encryption at Rest**:
  - Uploaded PDFs/images are encrypted using Fernet (`FILE_ENCRYPTION_KEY`) and written outside any web root with randomized UUID filenames.
  - Sensitive DB columns (`users.full_name`, `uploads.original_filename`, `uploads.patient_age_display`, `uploads.patient_sex_display`, `uploads.lab_name_display`, `extraction_runs.raw_ocr_payload`, `report_results.raw_test_name`, `value_text`, `value_numeric_enc`, `reference_low_enc`, `reference_high_enc`, `reference_text`, `raw_ocr_snapshot`) are encrypted at rest via `FIELD_ENCRYPTION_KEY`.
- **Password-Protected PDFs**: Never cracked and passwords are never persisted or queued to Redis/Celery.
- **No Real Patient Data**: Repository contains only synthetic fixture generation scripts (`scripts/generate_synthetic_reports.py`) and zero real reports. `.gitignore` and `scripts/check_no_uploads.py` pre-commit check block committing files inside `uploads/` or non-synthetic PDFs/images.
- **Admin Separation**: Admins see only aggregated statistics and upload metadata by default. Reading user report content requires `POST /api/v1/admin/uploads/{id}/content-access` with a written reason (`min_length=10`) that writes an immutable `AuditLog` record.
- **Log Masking**: Emails and identifiers are masked via `mask_email()` and `mask_identifier()` before logging.
- **Right to Delete**: `DELETE /api/v1/reports/{id}` removes DB records and deletes the encrypted file on disk.
- **HTTPS**: Terminate TLS 1.2+/1.3 at a reverse proxy (Caddy/Nginx/Traefik) in front of the Docker Compose stack.
