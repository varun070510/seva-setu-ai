"""Initial SEVA SETU AI schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-04
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("preferred_language", sa.String(10), nullable=False, server_default="en"),
        sa.Column("consent_given", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("consent_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "citizen_profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("state", sa.String(80), nullable=True),
        sa.Column("district", sa.String(80), nullable=True),
        sa.Column("occupation", sa.String(80), nullable=True),
        sa.Column("education", sa.String(80), nullable=True),
        sa.Column("annual_income", sa.Integer(), nullable=True),
        sa.Column("gender", sa.String(20), nullable=True),
        sa.Column("social_category", sa.String(40), nullable=True),
        sa.Column("area_type", sa.String(20), nullable=True),
        sa.Column("bpl_status", sa.Boolean(), nullable=True),
        sa.Column("owns_cultivable_land", sa.Boolean(), nullable=True),
        sa.Column("owns_pucca_house", sa.Boolean(), nullable=True),
        sa.Column("has_existing_lpg", sa.Boolean(), nullable=True),
        sa.Column("is_income_tax_payer", sa.Boolean(), nullable=True),
        sa.Column("class12_percentile", sa.Float(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_citizen_profiles_user_id", "citizen_profiles", ["user_id"], unique=True)
    op.create_index("ix_citizen_profiles_state", "citizen_profiles", ["state"])

    op.create_table(
        "schemes",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("government_level", sa.String(30), nullable=False),
        sa.Column("department", sa.String(255), nullable=False),
        sa.Column("state_applicability", sa.JSON(), nullable=False),
        sa.Column("income_limit", sa.Integer(), nullable=True),
        sa.Column("income_summary", sa.Text(), nullable=True),
        sa.Column("age_min", sa.Integer(), nullable=True),
        sa.Column("age_max", sa.Integer(), nullable=True),
        sa.Column("age_summary", sa.Text(), nullable=True),
        sa.Column("benefits", sa.Text(), nullable=False),
        sa.Column("application_process", sa.Text(), nullable=True),
        sa.Column("application_deadline", sa.String(255), nullable=True),
        sa.Column("application_url", sa.String(500), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False),
        sa.Column("last_verified_at", sa.String(40), nullable=False),
        sa.Column("verification_status", sa.String(40), nullable=False, server_default="verified"),
    )
    op.create_index("ix_schemes_name", "schemes", ["name"])
    op.create_index("ix_schemes_category", "schemes", ["category"])
    op.create_index("ix_schemes_government_level", "schemes", ["government_level"])

    op.create_table(
        "eligibility_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("field_name", sa.String(80), nullable=False),
        sa.Column("operator", sa.String(30), nullable=False),
        sa.Column("expected_value", sa.JSON(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_eligibility_rules_scheme_id", "eligibility_rules", ["scheme_id"])

    op.create_table(
        "required_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("obtain_from", sa.String(255), nullable=True),
    )
    op.create_index("ix_required_documents_scheme_id", "required_documents", ["scheme_id"])

    op.create_table(
        "recommendations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("eligibility_status", sa.String(20), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("matched_rules", sa.JSON(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=False),
        sa.Column("is_saved", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "scheme_id", name="uq_user_scheme_recommendation"),
    )

    op.create_table(
        "application_progress",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(80), nullable=False, server_default="Not Started"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "scheme_id", name="uq_user_scheme_progress"),
    )

    op.create_table(
        "agent_executions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("run_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("agent_name", sa.String(80), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("input_summary", sa.JSON(), nullable=False),
        sa.Column("output_summary", sa.JSON(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("execution_time", sa.Float(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_agent_executions_run_step", "agent_executions", ["run_id", "step_order"])

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.String(64), nullable=False, server_default="default"),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("language", sa.String(10), nullable=False, server_default="en"),
        sa.Column("run_id", sa.String(36), nullable=True),
        sa.Column("structured_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "uploaded_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("temp_path", sa.String(500), nullable=True),
        sa.Column("document_type", sa.String(80), nullable=False, server_default="unknown"),
        sa.Column("extracted_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("extracted_fields", sa.JSON(), nullable=False),
        sa.Column("ocr_engine", sa.String(80), nullable=False, server_default="unknown"),
        sa.Column("completeness_report", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("uploaded_documents")
    op.drop_table("chat_messages")
    op.drop_index("ix_agent_executions_run_step", table_name="agent_executions")
    op.drop_table("agent_executions")
    op.drop_table("application_progress")
    op.drop_table("recommendations")
    op.drop_index("ix_required_documents_scheme_id", table_name="required_documents")
    op.drop_table("required_documents")
    op.drop_index("ix_eligibility_rules_scheme_id", table_name="eligibility_rules")
    op.drop_table("eligibility_rules")
    op.drop_index("ix_schemes_government_level", table_name="schemes")
    op.drop_index("ix_schemes_category", table_name="schemes")
    op.drop_index("ix_schemes_name", table_name="schemes")
    op.drop_table("schemes")
    op.drop_index("ix_citizen_profiles_state", table_name="citizen_profiles")
    op.drop_index("ix_citizen_profiles_user_id", table_name="citizen_profiles")
    op.drop_table("citizen_profiles")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
