"""Add government gateway catalogue tables (jurisdictions, sources, api_registry, consent_records).

Revision ID: 0002_government_gateway
Revises: 0001_initial_schema
Create Date: 2026-12-04
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_government_gateway"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "jurisdictions",
        sa.Column("code", sa.String(10), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("jurisdiction_type", sa.String(30), nullable=False),
        sa.Column("main_portal_url", sa.String(500), nullable=False),
        sa.Column("citizen_service_portal_url", sa.String(500), nullable=False),
        sa.Column("discovery_status", sa.String(40), nullable=False, server_default="verified_via_igod"),
        sa.Column("portal_directory", sa.JSON(), nullable=False),
    )
    op.create_index("ix_jurisdictions_name", "jurisdictions", ["name"], unique=True)

    op.create_table(
        "government_sources",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("domain_agent", sa.String(80), nullable=False),
        sa.Column("government_level", sa.String(30), nullable=False),
        sa.Column("jurisdiction_code", sa.String(10), nullable=False, server_default="IN"),
        sa.Column("department", sa.String(255), nullable=False),
        sa.Column("official_url", sa.String(500), nullable=False),
        sa.Column("integration_mode", sa.String(80), nullable=False),
        sa.Column("source_status", sa.String(40), nullable=False, server_default="verified"),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("procedure_steps", sa.Text(), nullable=True),
        sa.Column("last_verified_at", sa.String(40), nullable=False),
    )
    op.create_index("ix_government_sources_name", "government_sources", ["name"])
    op.create_index("ix_government_sources_category", "government_sources", ["category"])
    op.create_index("ix_government_sources_domain_agent", "government_sources", ["domain_agent"])
    op.create_index("ix_government_sources_jurisdiction_code", "government_sources", ["jurisdiction_code"])

    op.create_table(
        "api_registry",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("provider_name", sa.String(160), nullable=False),
        sa.Column("api_name", sa.String(200), nullable=False),
        sa.Column("official_documentation_url", sa.String(500), nullable=False),
        sa.Column("base_url", sa.String(500), nullable=False),
        sa.Column("auth_type", sa.String(120), nullable=False),
        sa.Column("access_status", sa.String(40), nullable=False),
        sa.Column("data_categories", sa.Text(), nullable=False),
        sa.Column("permitted_purpose", sa.Text(), nullable=False),
        sa.Column("rate_limit", sa.String(200), nullable=False),
        sa.Column("last_checked_at", sa.String(40), nullable=False),
        sa.Column("owner_department", sa.String(200), nullable=False),
    )

    op.create_table(
        "consent_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider_name", sa.String(120), nullable=False),
        sa.Column("scope", sa.String(255), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="granted"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_consent_records_user_id", "consent_records", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_consent_records_user_id", table_name="consent_records")
    op.drop_table("consent_records")
    op.drop_table("api_registry")
    op.drop_index("ix_government_sources_jurisdiction_code", table_name="government_sources")
    op.drop_index("ix_government_sources_domain_agent", table_name="government_sources")
    op.drop_index("ix_government_sources_category", table_name="government_sources")
    op.drop_index("ix_government_sources_name", table_name="government_sources")
    op.drop_table("government_sources")
    op.drop_index("ix_jurisdictions_name", table_name="jurisdictions")
    op.drop_table("jurisdictions")
