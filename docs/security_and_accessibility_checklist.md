# Security & Accessibility Checklist

## Security Checklist
- [x] Extension allow-list, MIME allow-list, AND magic-byte validation on backend
- [x] Frontend pre-validation matching backend rules
- [x] Configurable max file size (default 10 MB) and max PDF page count (default 10)
- [x] Password-protected PDF detection returning `PASSWORD_REQUIRED` (no cracking, never stored, never sent to Celery queue)
- [x] Pluggable malware scan hook (`NoOpScanner` default + `ClamAVScanner` adapter stub)
- [x] Encrypted file storage outside web root with randomized UUID filenames (`Fernet`)
- [x] Encrypted sensitive DB columns (`Fernet` `TypeDecorator`)
- [x] Argon2 password hashing (`pwdlib[argon2]`)
- [x] Short-lived JWT access tokens + rotating SHA-256-hashed refresh tokens
- [x] Login rate limiting + account lockout after repeated failures
- [x] Role-based access control (`USER` / `ADMIN`) on every protected endpoint
- [x] Ownership checks on every user report read/verify/preview/delete endpoint
- [x] Admin privacy boundary: metadata-only by default; content access requires logged written reason
- [x] Audit log recording sensitive actions without leaking clinical values
- [x] Masked identifiers in logs
- [x] Cascading deletion removes DB records AND encrypted files on disk
- [x] `.gitignore` + pre-commit script blocking `uploads/` and non-synthetic PDFs/images
- [x] Security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`)
- [ ] Production deployment: enable HTTPS/TLS reverse proxy, strong env secrets, ClamAV daemon, and persistent Redis rate limiter

## Accessibility Checklist (WCAG 2.1 AA Target)
- [x] Skip-to-main-content link in `Layout`
- [x] Semantic landmarks (`header`, `nav`, `main`, `footer`, `aside[role="note"]`)
- [x] High-contrast color palette (slate-900 / teal-800 / amber-950 / rose-900)
- [x] Visible keyboard focus outlines (`:focus-visible`)
- [x] Explicit `<label htmlFor>` / `aria-label` on form controls, table row inputs, and icon buttons
- [x] Live status/error announcements (`role="alert"`, `role="status"`, `aria-live="polite"`)
- [x] Mobile-responsive navigation drawer and horizontally scrollable tables
- [x] Plain-language headings and labels (no medical jargon)
- [x] i18n scaffold ready for English (`en`, default) and Tamil (`ta`, placeholder)
