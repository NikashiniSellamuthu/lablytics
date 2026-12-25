"""Initial database schema migration.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(32), nullable=False, unique=True),
        sa.Column("description", sa.String(255), nullable=True),
    )
    op.create_index("ix_roles_name", "roles", ["name"])

    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("role_id", sa.String(36), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("preferred_language", sa.String(10), nullable=False, server_default="en"),
        sa.Column("failed_login_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])

    op.create_table(
        "report_types",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("code", sa.String(32), nullable=False, unique=True),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("parser_version", sa.String(32), nullable=False, server_default="1.0.0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_report_types_code", "report_types", ["code"])

    op.create_table(
        "canonical_tests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("report_type_id", sa.String(36), sa.ForeignKey("report_types.id", ondelete="SET NULL"), nullable=True),
        sa.Column("canonical_name", sa.String(120), nullable=False, unique=True),
        sa.Column("display_name", sa.String(160), nullable=False),
        sa.Column("default_unit", sa.String(40), nullable=True),
        sa.Column("description", sa.String(255), nullable=True),
    )
    op.create_index("ix_canonical_tests_canonical_name", "canonical_tests", ["canonical_name"])

    op.create_table(
        "test_synonyms",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("canonical_test_id", sa.String(36), sa.ForeignKey("canonical_tests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("synonym", sa.String(160), nullable=False),
        sa.Column("synonym_normalized", sa.String(160), nullable=False),
        sa.Column("source", sa.String(32), nullable=False, server_default="config"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("canonical_test_id", "synonym_normalized", name="uq_canonical_synonym"),
    )
    op.create_index("ix_test_synonyms_synonym_normalized", "test_synonyms", ["synonym_normalized"])

    op.create_table(
        "synonym_change_history",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("report_type_code", sa.String(32), nullable=True),
        sa.Column("canonical_name", sa.String(120), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("previous_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "unit_conversions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("canonical_name", sa.String(120), nullable=True),
        sa.Column("from_unit", sa.String(40), nullable=False),
        sa.Column("to_unit", sa.String(40), nullable=False),
        sa.Column("multiplier", sa.Float(), nullable=False),
        sa.Column("offset", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.UniqueConstraint("from_unit", "to_unit", "canonical_name", name="uq_unit_conv"),
    )

    op.create_table(
        "uploads",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_type_id", sa.String(36), sa.ForeignKey("report_types.id", ondelete="SET NULL"), nullable=True),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("encrypted_path", sa.String(512), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("file_extension", sa.String(16), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(32), nullable=False, server_default="QUEUED"),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_message", sa.String(512), nullable=True),
        sa.Column("report_date", sa.Date(), nullable=True),
        sa.Column("patient_age_display", sa.Text(), nullable=True),
        sa.Column("patient_sex_display", sa.Text(), nullable=True),
        sa.Column("lab_name_display", sa.Text(), nullable=True),
        sa.Column("report_type_detected", sa.String(32), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_uploads_user_id", "uploads", ["user_id"])
    op.create_index("ix_uploads_status", "uploads", ["status"])
    op.create_index("ix_uploads_report_date", "uploads", ["report_date"])

    op.create_table(
        "extraction_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("upload_id", sa.String(36), sa.ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("parser_name", sa.String(64), nullable=False),
        sa.Column("parser_version", sa.String(32), nullable=False),
        sa.Column("extraction_method", sa.String(32), nullable=False),
        sa.Column("raw_ocr_payload", sa.Text(), nullable=True),
        sa.Column("quality_metrics", sa.JSON(), nullable=False),
        sa.Column("overall_confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("needs_review_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("missing_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_extraction_runs_upload_id", "extraction_runs", ["upload_id"])

    op.create_table(
        "report_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("upload_id", sa.String(36), sa.ForeignKey("uploads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("canonical_test_id", sa.String(36), sa.ForeignKey("canonical_tests.id", ondelete="SET NULL"), nullable=True),
        sa.Column("canonical_name", sa.String(120), nullable=True),
        sa.Column("raw_test_name", sa.Text(), nullable=False),
        sa.Column("value_text", sa.Text(), nullable=True),
        sa.Column("value_numeric_enc", sa.Text(), nullable=True),
        sa.Column("unit", sa.String(40), nullable=True),
        sa.Column("reference_low_enc", sa.Text(), nullable=True),
        sa.Column("reference_high_enc", sa.Text(), nullable=True),
        sa.Column("reference_text", sa.Text(), nullable=True),
        sa.Column("specimen", sa.String(80), nullable=True),
        sa.Column("method", sa.String(120), nullable=True),
        sa.Column("source_page", sa.Integer(), nullable=True),
        sa.Column("bbox", sa.JSON(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(32), nullable=False, server_default="NEEDS_REVIEW"),
        sa.Column("raw_ocr_snapshot", sa.Text(), nullable=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verified_by_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_report_results_upload_id", "report_results", ["upload_id"])
    op.create_index("ix_report_results_canonical_name", "report_results", ["canonical_name"])
    op.create_index("ix_report_results_is_verified", "report_results", ["is_verified"])
    op.create_index("ix_results_upload_canonical", "report_results", ["upload_id", "canonical_name"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.String(64), nullable=True),
        sa.Column("reason", sa.String(512), nullable=True),
        sa.Column("ip_address", sa.String(64), nullable=True),
        sa.Column("event_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])

    op.create_table(
        "ml_models",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("algorithm", sa.String(64), nullable=False, server_default="IsolationForest"),
        sa.Column("training_data_source", sa.String(64), nullable=False, server_default="SYNTHETIC"),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("artifact_path", sa.String(512), nullable=True),
        sa.Column("model_card_path", sa.String(512), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "system_settings",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("updated_by_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for table in [
        "system_settings",
        "ml_models",
        "audit_logs",
        "report_results",
        "extraction_runs",
        "uploads",
        "unit_conversions",
        "synonym_change_history",
        "test_synonyms",
        "canonical_tests",
        "report_types",
        "refresh_tokens",
        "users",
        "roles",
    ]:
        op.drop_table(table)
