"""Application settings loaded from environment variables."""
from functools import lru_cache
from pathlib import Path
from typing import List

from cryptography.fernet import Fernet
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    ENVIRONMENT: str = "development"
    APP_NAME: str = "LABLYTICS"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # Database
    DATABASE_URL: str = "sqlite:///./lablytics_dev.db"

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    USE_CELERY: bool = False

    # JWT
    JWT_SECRET_KEY: str = "dev-only-change-me-in-production-not-for-real-use-0123456789"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Encryption keys (Fernet base64 32-byte keys).
    # In production these MUST be provided via environment variables.
    FILE_ENCRYPTION_KEY: str = ""
    FIELD_ENCRYPTION_KEY: str = ""

    # Storage (outside web root)
    UPLOAD_STORAGE_DIR: str = str(Path.cwd() / "encrypted_uploads_dev")
    MAX_UPLOAD_SIZE_MB: int = 10
    MAX_PDF_PAGES: int = 10
    ALLOWED_EXTENSIONS: str = "pdf,png,jpg,jpeg"

    # OCR & analytics thresholds
    OCR_CONFIDENCE_THRESHOLD: float = 0.75
    BLUR_LAPLACIAN_THRESHOLD: float = 80.0
    LOW_RES_MIN_DIM: int = 600
    TREND_STABILITY_THRESHOLD_PCT: float = 5.0
    MIN_OUTLIER_SAMPLES: int = 5
    TESSERACT_CMD: str = ""

    # Security / auth protections
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60
    LOGIN_RATE_LIMIT_MAX_REQUESTS: int = 10

    # Malware scanning
    MALWARE_SCANNER: str = "noop"  # noop | clamav
    CLAMAV_HOST: str = "localhost"
    CLAMAV_PORT: int = 3310

    # ML artifacts
    ML_ARTIFACTS_DIR: str = str(Path(__file__).resolve().parents[3] / "ml" / "artifacts")

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def allowed_extensions_list(self) -> List[str]:
        return [e.strip().lower().lstrip(".") for e in self.ALLOWED_EXTENSIONS.split(",") if e.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @field_validator("OCR_CONFIDENCE_THRESHOLD")
    @classmethod
    def validate_conf_threshold(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("OCR_CONFIDENCE_THRESHOLD must be between 0.0 and 1.0")
        return v

    def get_file_encryption_key(self) -> bytes:
        if self.FILE_ENCRYPTION_KEY:
            return self.FILE_ENCRYPTION_KEY.encode("utf-8")
        if self.ENVIRONMENT == "production":
            raise RuntimeError("FILE_ENCRYPTION_KEY must be set in production")
        # Deterministic dev/test key derivation only when unset outside production.
        return _derive_dev_fernet_key(f"file:{self.JWT_SECRET_KEY}")

    def get_field_encryption_key(self) -> bytes:
        if self.FIELD_ENCRYPTION_KEY:
            return self.FIELD_ENCRYPTION_KEY.encode("utf-8")
        if self.ENVIRONMENT == "production":
            raise RuntimeError("FIELD_ENCRYPTION_KEY must be set in production")
        return _derive_dev_fernet_key(f"field:{self.JWT_SECRET_KEY}")


def _derive_dev_fernet_key(seed: str) -> bytes:
    """Derive a valid Fernet key for local development/testing only."""
    import base64
    import hashlib

    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(digest)
    # Sanity check key format
    Fernet(key)
    return key


@lru_cache
def get_settings() -> Settings:
    return Settings()
