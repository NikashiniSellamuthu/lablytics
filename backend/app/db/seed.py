"""Seed script: roles, report types, canonical tests, synonyms, unit conversions,
default system settings, initial ML model metadata, and optional env-configured accounts.

Credentials are ONLY read from environment variables and NEVER hardcoded.
"""
import os
from pathlib import Path
import sys
import yaml

# Allow running via `python -m app.db.seed`
from app.core.config import get_settings
from app.core.constants import RoleName
from app.core.security import hash_password
from app.db.models import (
    CanonicalTest,
    MLModelRecord,
    ReportType,
    Role,
    SystemSetting,
    TestSynonym,
    UnitConversion,
    User,
)
from app.db.session import SessionLocal

CONFIGS_DIR = Path(__file__).resolve().parents[1] / "services" / "parsers" / "configs"


def _normalize_synonym(text: str) -> str:
    return " ".join(text.strip().lower().replace(".", "").split())


def seed_database() -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        # 1. Roles
        roles: dict[str, Role] = {}
        for role_name, desc in [
            (RoleName.USER.value, "Standard user managing their own lab reports"),
            (RoleName.ADMIN.value, "System administrator (no default report content access)"),
        ]:
            role = db.query(Role).filter(Role.name == role_name).first()
            if not role:
                role = Role(name=role_name, description=desc)
                db.add(role)
                db.flush()
            roles[role_name] = role

        # 2. Report types, canonical tests, and versioned synonyms from YAML
        for cfg_name in ["cbc.yaml", "kft.yaml", "lft.yaml", "lipid.yaml"]:
            cfg_path = CONFIGS_DIR / cfg_name
            if not cfg_path.exists():
                continue
            with cfg_path.open("r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
            rt = db.query(ReportType).filter(ReportType.code == data["report_type"]).first()
            if not rt:
                rt = ReportType(
                    code=data["report_type"],
                    display_name=data["display_name"],
                    parser_version=str(data.get("parser_version", "1.0.0")),
                    is_active=True,
                )
                db.add(rt)
                db.flush()
            for t in data.get("tests", []):
                ct = (
                    db.query(CanonicalTest)
                    .filter(CanonicalTest.canonical_name == t["canonical_name"])
                    .first()
                )
                if not ct:
                    ct = CanonicalTest(
                        report_type_id=rt.id,
                        canonical_name=t["canonical_name"],
                        display_name=t["display_name"],
                        default_unit=t.get("default_unit"),
                    )
                    db.add(ct)
                    db.flush()
                for syn in t.get("synonyms", []):
                    norm = _normalize_synonym(syn)
                    exists = (
                        db.query(TestSynonym)
                        .filter(
                            TestSynonym.canonical_test_id == ct.id,
                            TestSynonym.synonym_normalized == norm,
                        )
                        .first()
                    )
                    if not exists:
                        db.add(
                            TestSynonym(
                                canonical_test_id=ct.id,
                                synonym=syn,
                                synonym_normalized=norm,
                                source="config",
                            )
                        )

        # Generic fallback report type
        if not db.query(ReportType).filter(ReportType.code == "GENERIC").first():
            db.add(
                ReportType(
                    code="GENERIC",
                    display_name="Unrecognized / Generic Report",
                    parser_version="1.0.0",
                    is_active=True,
                )
            )

        # 3. Unit conversions
        conv_path = CONFIGS_DIR / "unit_conversions.yaml"
        if conv_path.exists():
            with conv_path.open("r", encoding="utf-8") as fh:
                conv_data = yaml.safe_load(fh)
            for item in conv_data.get("conversions", []):
                existing = (
                    db.query(UnitConversion)
                    .filter(
                        UnitConversion.canonical_name == item.get("canonical_name"),
                        UnitConversion.from_unit == item["from_unit"],
                        UnitConversion.to_unit == item["to_unit"],
                    )
                    .first()
                )
                if not existing:
                    db.add(
                        UnitConversion(
                            canonical_name=item.get("canonical_name"),
                            from_unit=item["from_unit"],
                            to_unit=item["to_unit"],
                            multiplier=float(item["multiplier"]),
                            offset=float(item.get("offset", 0.0)),
                            is_verified=True,
                        )
                    )

        # 4. System settings
        defaults = {
            "max_upload_size_mb": (settings.MAX_UPLOAD_SIZE_MB, "Maximum upload size in MB"),
            "max_pdf_pages": (settings.MAX_PDF_PAGES, "Maximum allowed PDF pages per report"),
            "ocr_confidence_threshold": (
                settings.OCR_CONFIDENCE_THRESHOLD,
                "Minimum extraction confidence before marking NEEDS_REVIEW",
            ),
            "allowed_formats": (
                settings.allowed_extensions_list,
                "Allowed file extensions for lab report upload",
            ),
            "trend_stability_threshold_pct": (
                settings.TREND_STABILITY_THRESHOLD_PCT,
                "Percent change threshold within which consecutive values are labeled stable",
            ),
            "min_outlier_samples": (
                settings.MIN_OUTLIER_SAMPLES,
                "Minimum confirmed reports per test required for statistical outlier comparison",
            ),
        }
        for key, (val, desc) in defaults.items():
            if not db.query(SystemSetting).filter(SystemSetting.key == key).first():
                db.add(SystemSetting(key=key, value=val, description=desc))

        # 5. Initial ML model metadata (statistical IsolationForest demo)
        if not db.query(MLModelRecord).first():
            db.add(
                MLModelRecord(
                    model_name="per_user_isolation_forest",
                    version="1.0.0",
                    algorithm="IsolationForest",
                    training_data_source="SYNTHETIC",
                    metrics={
                        "min_samples": settings.MIN_OUTLIER_SAMPLES,
                        "contamination": "auto",
                        "note": "Demonstration statistical model only; requires clinical validation before real use.",
                    },
                    artifact_path=None,
                    model_card_path="ml/model_card.md",
                    is_active=True,
                )
            )

        # 6. Env-configured admin account (optional; skipped if env vars unset)
        admin_email = os.getenv("SEED_ADMIN_EMAIL")
        admin_password = os.getenv("SEED_ADMIN_PASSWORD")
        admin_name = os.getenv("SEED_ADMIN_NAME", "System Administrator")
        if admin_email and admin_password:
            if not db.query(User).filter(User.email == admin_email.lower()).first():
                db.add(
                    User(
                        email=admin_email.lower(),
                        password_hash=hash_password(admin_password),
                        full_name=admin_name,
                        role_id=roles[RoleName.ADMIN.value].id,
                        is_active=True,
                        email_verified=True,
                    )
                )
                print("[seed] Created admin account from SEED_ADMIN_EMAIL.")
        else:
            print("[seed] SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD not set; skipping admin user seed.")

        # 7. Env-configured synthetic demo user account (optional)
        user_email = os.getenv("SEED_USER_EMAIL")
        user_password = os.getenv("SEED_USER_PASSWORD")
        user_name = os.getenv("SEED_USER_NAME", "Synthetic Demo User")
        if user_email and user_password:
            if not db.query(User).filter(User.email == user_email.lower()).first():
                db.add(
                    User(
                        email=user_email.lower(),
                        password_hash=hash_password(user_password),
                        full_name=user_name,
                        role_id=roles[RoleName.USER.value].id,
                        is_active=True,
                        email_verified=True,
                    )
                )
                print("[seed] Created synthetic demo user from SEED_USER_EMAIL.")
        else:
            print("[seed] SEED_USER_EMAIL / SEED_USER_PASSWORD not set; skipping demo user seed.")

        db.commit()
        print("[seed] Database seed completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
    sys.exit(0)
