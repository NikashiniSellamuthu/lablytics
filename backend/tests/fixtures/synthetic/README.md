# Synthetic Test Fixtures

Run `python scripts/generate_synthetic_reports.py` from the repository root to populate
this folder with watermarked (`SYNTHETIC - NOT A REAL REPORT`) CBC, KFT, LFT, and Lipid
Profile PDFs and PNGs (including clean, blurred, rotated, and noisy variants).

Pre-commit check `scripts/check_no_uploads.py` allows synthetic media **only** inside this directory.
