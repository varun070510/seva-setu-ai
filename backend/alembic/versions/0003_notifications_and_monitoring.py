"""Add smart notification, scheme monitoring, deadline tracking, and reminder tables.

Revision ID: 0003_notifications_and_monitoring
Revises: 0002_government_gateway
Create Date: 2026-12-05
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_notifications_and_monitoring"
down_revision = "0002_government_gateway"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("role", sa.String(20), nullable=False, server_default="citizen"))

    with op.batch_alter_table("schemes") as batch_op:
        batch_op.add_column(sa.Column("application_open_date", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("application_close_date", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("deadline_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("deadline_timezone", sa.String(64), nullable=False, server_default="Asia/Kolkata"))
        batch_op.add_column(sa.Column("deadline_extended", sa.Boolean(), nullable=False, server_default=sa.false()))

    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("new_scheme_alerts", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("scheme_update_alerts", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("deadline_reminders", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("incomplete_application_reminders", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("preferred_frequency", sa.String(20), nullable=False, server_default="immediate"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_notification_preferences_user_id", "notification_preferences", ["user_id"], unique=True)

    op.create_table(
        "scheme_updates",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=True),
        sa.Column("scheme_name", sa.String(255), nullable=False),
        sa.Column("update_type", sa.String(50), nullable=False),
        sa.Column("previous_data", sa.JSON(), nullable=False),
        sa.Column("updated_data", sa.JSON(), nullable=False),
        sa.Column("source_url", sa.String(500), nullable=False),
        sa.Column("published_at", sa.String(60), nullable=True),
        sa.Column("verification_status", sa.String(30), nullable=False, server_default="NEEDS_REVIEW"),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
    )
    op.create_index("ix_scheme_updates_scheme_id", "scheme_updates", ["scheme_id"])
    op.create_index("ix_scheme_updates_scheme_name", "scheme_updates", ["scheme_name"])
    op.create_index("ix_scheme_updates_update_type", "scheme_updates", ["update_type"])
    op.create_index("ix_scheme_updates_verification_status", "scheme_updates", ["verification_status"])
    op.create_index("ix_scheme_updates_status_detected", "scheme_updates", ["verification_status", "detected_at"])

    op.create_table(
        "notification_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=True),
        sa.Column(
            "application_progress_id",
            sa.String(36),
            sa.ForeignKey("application_progress.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("notification_type", sa.String(50), nullable=False),
        sa.Column("subject", sa.String(300), nullable=False),
        sa.Column("summary_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("delivery_status", sa.String(40), nullable=False, server_default="queued"),
        sa.Column("provider_name", sa.String(40), nullable=True),
        sa.Column("provider_message_id", sa.String(255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deduplication_key", sa.String(255), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "deduplication_key", name="uq_notification_log_user_dedup"),
    )
    op.create_index("ix_notification_logs_user_id", "notification_logs", ["user_id"])
    op.create_index("ix_notification_logs_scheme_id", "notification_logs", ["scheme_id"])
    op.create_index("ix_notification_logs_application_progress_id", "notification_logs", ["application_progress_id"])
    op.create_index("ix_notification_logs_notification_type", "notification_logs", ["notification_type"])
    op.create_index("ix_notification_logs_delivery_status", "notification_logs", ["delivery_status"])
    op.create_index("ix_notification_logs_user_created", "notification_logs", ["user_id", "created_at"])

    op.create_table(
        "scheduled_reminders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scheme_id", sa.String(80), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column(
            "application_progress_id",
            sa.String(36),
            sa.ForeignKey("application_progress.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("reminder_type", sa.String(50), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="pending"),
        sa.Column("deduplication_key", sa.String(255), nullable=False),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "deduplication_key", name="uq_scheduled_reminder_user_dedup"),
    )
    op.create_index("ix_scheduled_reminders_user_id", "scheduled_reminders", ["user_id"])
    op.create_index("ix_scheduled_reminders_scheme_id", "scheduled_reminders", ["scheme_id"])
    op.create_index("ix_scheduled_reminders_application_progress_id", "scheduled_reminders", ["application_progress_id"])
    op.create_index("ix_scheduled_reminders_scheduled_at", "scheduled_reminders", ["scheduled_at"])
    op.create_index("ix_scheduled_reminders_status", "scheduled_reminders", ["status"])
    op.create_index("ix_scheduled_reminders_status_due", "scheduled_reminders", ["status", "scheduled_at"])


def downgrade() -> None:
    op.drop_index("ix_scheduled_reminders_status_due", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_status", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_scheduled_at", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_application_progress_id", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_scheme_id", table_name="scheduled_reminders")
    op.drop_index("ix_scheduled_reminders_user_id", table_name="scheduled_reminders")
    op.drop_table("scheduled_reminders")

    op.drop_index("ix_notification_logs_user_created", table_name="notification_logs")
    op.drop_index("ix_notification_logs_delivery_status", table_name="notification_logs")
    op.drop_index("ix_notification_logs_notification_type", table_name="notification_logs")
    op.drop_index("ix_notification_logs_application_progress_id", table_name="notification_logs")
    op.drop_index("ix_notification_logs_scheme_id", table_name="notification_logs")
    op.drop_index("ix_notification_logs_user_id", table_name="notification_logs")
    op.drop_table("notification_logs")

    op.drop_index("ix_scheme_updates_status_detected", table_name="scheme_updates")
    op.drop_index("ix_scheme_updates_verification_status", table_name="scheme_updates")
    op.drop_index("ix_scheme_updates_update_type", table_name="scheme_updates")
    op.drop_index("ix_scheme_updates_scheme_name", table_name="scheme_updates")
    op.drop_index("ix_scheme_updates_scheme_id", table_name="scheme_updates")
    op.drop_table("scheme_updates")

    op.drop_index("ix_notification_preferences_user_id", table_name="notification_preferences")
    op.drop_table("notification_preferences")

    with op.batch_alter_table("schemes") as batch_op:
        batch_op.drop_column("deadline_extended")
        batch_op.drop_column("deadline_timezone")
        batch_op.drop_column("deadline_verified")
        batch_op.drop_column("application_close_date")
        batch_op.drop_column("application_open_date")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("role")
