"""SQLAlchemy 2.x ORM models for LABLYTICS."""
from datetime import date, datetime, timezone
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, EncryptedJSON, EncryptedString


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    users: Mapped[List["User"]] = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # Full name is encrypted at rest to protect personal identifiers.
    full_name: Mapped[str] = mapped_column(EncryptedString, nullable=False)
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    role: Mapped["Role"] = relationship("Role", back_populates="users")
    uploads: Mapped[List["Upload"]] = relationship(
        "Upload",
        back_populates="user",
        foreign_keys="Upload.user_id",
        cascade="all, delete-orphan",
    )
    refresh_tokens: Mapped[List["RefreshToken"]] = relationship(
        "RefreshToken", back_populates="user", cascade="all, delete-orphan"
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="refresh_tokens")


class ReportType(Base):
    __tablename__ = "report_types"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    parser_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    canonical_tests: Mapped[List["CanonicalTest"]] = relationship(
        "CanonicalTest", back_populates="report_type"
    )


class CanonicalTest(Base):
    __tablename__ = "canonical_tests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    report_type_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("report_types.id", ondelete="SET NULL"), nullable=True
    )
    canonical_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    default_unit: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    report_type: Mapped[Optional["ReportType"]] = relationship(
        "ReportType", back_populates="canonical_tests"
    )
    synonyms: Mapped[List["TestSynonym"]] = relationship(
        "TestSynonym", back_populates="canonical_test", cascade="all, delete-orphan"
    )


class TestSynonym(Base):
    __tablename__ = "test_synonyms"
    __table_args__ = (
        UniqueConstraint("canonical_test_id", "synonym_normalized", name="uq_canonical_synonym"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    canonical_test_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("canonical_tests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    synonym: Mapped[str] = mapped_column(String(160), nullable=False)
    synonym_normalized: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(32), default="config", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    canonical_test: Mapped["CanonicalTest"] = relationship(
        "CanonicalTest", back_populates="synonyms"
    )


class SynonymChangeHistory(Base):
    __tablename__ = "synonym_change_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    report_type_code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    canonical_name: Mapped[str] = mapped_column(String(120), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)  # ADD | DELETE | VERSION_BUMP
    previous_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class UnitConversion(Base):
    __tablename__ = "unit_conversions"
    __table_args__ = (
        UniqueConstraint("from_unit", "to_unit", "canonical_name", name="uq_unit_conv"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    canonical_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    from_unit: Mapped[str] = mapped_column(String(40), nullable=False)
    to_unit: Mapped[str] = mapped_column(String(40), nullable=False)
    multiplier: Mapped[float] = mapped_column(Float, nullable=False)
    offset: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Upload(Base):
    __tablename__ = "uploads"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    report_type_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("report_types.id", ondelete="SET NULL"), nullable=True
    )
    original_filename: Mapped[str] = mapped_column(EncryptedString, nullable=False)
    encrypted_path: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", nullable=False, index=True)
    error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    # Report metadata (optional, display only; never used to override reference ranges).
    report_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    patient_age_display: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    patient_sex_display: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    lab_name_display: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    report_type_detected: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="uploads", foreign_keys=[user_id])
    report_type: Mapped[Optional["ReportType"]] = relationship("ReportType")
    extraction_runs: Mapped[List["ExtractionRun"]] = relationship(
        "ExtractionRun", back_populates="upload", cascade="all, delete-orphan"
    )
    results: Mapped[List["ReportResult"]] = relationship(
        "ReportResult", back_populates="upload", cascade="all, delete-orphan"
    )


class ExtractionRun(Base):
    __tablename__ = "extraction_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    upload_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parser_name: Mapped[str] = mapped_column(String(64), nullable=False)
    parser_version: Mapped[str] = mapped_column(String(32), nullable=False)
    extraction_method: Mapped[str] = mapped_column(String(32), nullable=False)  # text_layer | ocr | mixed
    # Encrypted raw OCR text and parsed rows preserved for auditability alongside verified data.
    raw_ocr_payload: Mapped[Optional[Any]] = mapped_column(EncryptedJSON, nullable=True)
    quality_metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    needs_review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    missing_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    upload: Mapped["Upload"] = relationship("Upload", back_populates="extraction_runs")


class ReportResult(Base):
    __tablename__ = "report_results"
    __table_args__ = (
        Index("ix_results_upload_canonical", "upload_id", "canonical_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    upload_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    canonical_test_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("canonical_tests.id", ondelete="SET NULL"), nullable=True
    )
    canonical_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    raw_test_name: Mapped[str] = mapped_column(EncryptedString, nullable=False)
    # Extracted & verified values are encrypted at rest.
    value_text: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    value_numeric_enc: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    reference_low_enc: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    reference_high_enc: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    reference_text: Mapped[Optional[str]] = mapped_column(EncryptedString, nullable=True)
    specimen: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    method: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_page: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bbox: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # Field verification status: OK | NEEDS_REVIEW | MISSING
    status: Mapped[str] = mapped_column(String(32), default="NEEDS_REVIEW", nullable=False)
    # Preserve raw OCR snapshot separately from user-verified version.
    raw_ocr_snapshot: Mapped[Optional[Any]] = mapped_column(EncryptedJSON, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    verified_by_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    upload: Mapped["Upload"] = relationship("Upload", back_populates="results")
    canonical_test: Mapped[Optional["CanonicalTest"]] = relationship("CanonicalTest")

    def get_numeric(self, attr: str) -> Optional[float]:
        raw = getattr(self, attr)
        if raw is None or raw == "":
            return None
        try:
            return float(raw)
        except ValueError:
            return None

    @property
    def value_numeric(self) -> Optional[float]:
        return self.get_numeric("value_numeric_enc")

    @property
    def reference_low(self) -> Optional[float]:
        return self.get_numeric("reference_low_enc")

    @property
    def reference_high(self) -> Optional[float]:
        return self.get_numeric("reference_high_enc")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    event_metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)


class MLModelRecord(Base):
    __tablename__ = "ml_models"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(64), default="IsolationForest", nullable=False)
    training_data_source: Mapped[str] = mapped_column(
        String(64), default="SYNTHETIC", nullable=False
    )  # SYNTHETIC | CONSENTED_USER_HISTORY
    metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    artifact_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    model_card_path: Mapped[str] = mapped_column(String(512), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    updated_by_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )
