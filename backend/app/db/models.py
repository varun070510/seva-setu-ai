from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    consent_given: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    consent_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    profile: Mapped[Optional["CitizenProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    progress_items: Mapped[List["ApplicationProgress"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[List["ChatMessage"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    documents: Mapped[List["UploadedDocument"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class CitizenProfile(Base):
    __tablename__ = "citizen_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    occupation: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    education: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    annual_income: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Non-sensitive eligibility dimensions (never Aadhaar / bank numbers)
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    social_category: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    area_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    bpl_status: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    owns_cultivable_land: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    owns_pucca_house: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    has_existing_lpg: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    is_income_tax_payer: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    class12_percentile: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="profile")


class Scheme(Base):
    __tablename__ = "schemes"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    government_level: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(255), nullable=False)
    state_applicability: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    income_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    income_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    age_min: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    age_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    age_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    benefits: Mapped[str] = mapped_column(Text, nullable=False)
    application_process: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    application_deadline: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    application_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    last_verified_at: Mapped[str] = mapped_column(String(40), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), default="verified", nullable=False)

    rules: Mapped[List["EligibilityRule"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    required_documents: Mapped[List["RequiredDocument"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    progress_items: Mapped[List["ApplicationProgress"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )


class EligibilityRule(Base):
    __tablename__ = "eligibility_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_id: Mapped[str] = mapped_column(
        String(80), ForeignKey("schemes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    field_name: Mapped[str] = mapped_column(String(80), nullable=False)
    operator: Mapped[str] = mapped_column(String(30), nullable=False)
    expected_value: Mapped[Any] = mapped_column(JSON, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="rules")


class RequiredDocument(Base):
    __tablename__ = "required_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scheme_id: Mapped[str] = mapped_column(
        String(80), ForeignKey("schemes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    obtain_from: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    scheme: Mapped["Scheme"] = relationship(back_populates="required_documents")


class Recommendation(Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        UniqueConstraint("user_id", "scheme_id", name="uq_user_scheme_recommendation"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scheme_id: Mapped[str] = mapped_column(
        String(80), ForeignKey("schemes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    eligibility_status: Mapped[str] = mapped_column(String(20), nullable=False)  # PASS | FAIL | UNKNOWN
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    matched_rules: Mapped[Any] = mapped_column(JSON, nullable=False, default=dict)
    citations: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    is_saved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="recommendations")
    scheme: Mapped["Scheme"] = relationship(back_populates="recommendations")


class ApplicationProgress(Base):
    __tablename__ = "application_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "scheme_id", name="uq_user_scheme_progress"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scheme_id: Mapped[str] = mapped_column(
        String(80), ForeignKey("schemes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(80), default="Not Started", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="progress_items")
    scheme: Mapped["Scheme"] = relationship(back_populates="progress_items")


class AgentExecution(Base):
    __tablename__ = "agent_executions"
    __table_args__ = (Index("ix_agent_executions_run_step", "run_id", "step_order"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    run_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False)
    step_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # completed | warning | failed | skipped
    input_summary: Mapped[Any] = mapped_column(JSON, nullable=False, default=dict)
    output_summary: Mapped[Any] = mapped_column(JSON, nullable=False, default=dict)
    citations: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    warnings: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    execution_time: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[str] = mapped_column(String(64), index=True, default="default", nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    run_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    structured_payload: Mapped[Any] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="chat_messages")


class UploadedDocument(Base):
    __tablename__ = "uploaded_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    temp_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    document_type: Mapped[str] = mapped_column(String(80), default="unknown", nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    extracted_fields: Mapped[Any] = mapped_column(JSON, default=dict, nullable=False)
    ocr_engine: Mapped[str] = mapped_column(String(80), default="unknown", nullable=False)
    completeness_report: Mapped[Any] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="documents")


class Jurisdiction(Base):
    __tablename__ = "jurisdictions"

    code: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    jurisdiction_type: Mapped[str] = mapped_column(String(30), nullable=False)  # Central | State | Union Territory
    main_portal_url: Mapped[str] = mapped_column(String(500), nullable=False)
    citizen_service_portal_url: Mapped[str] = mapped_column(String(500), nullable=False)
    discovery_status: Mapped[str] = mapped_column(String(40), default="verified_via_igod", nullable=False)
    portal_directory: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)


class GovernmentSource(Base):
    __tablename__ = "government_sources"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    domain_agent: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    government_level: Mapped[str] = mapped_column(String(30), index=True, nullable=False)
    jurisdiction_code: Mapped[str] = mapped_column(String(10), index=True, default="IN", nullable=False)
    department: Mapped[str] = mapped_column(String(255), nullable=False)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    integration_mode: Mapped[str] = mapped_column(String(80), nullable=False)
    source_status: Mapped[str] = mapped_column(String(40), default="verified", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    procedure_steps: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_verified_at: Mapped[str] = mapped_column(String(40), nullable=False)


class ApiRegistryEntry(Base):
    __tablename__ = "api_registry"

    id: Mapped[str] = mapped_column(String(80), primary_key=True)
    provider_name: Mapped[str] = mapped_column(String(160), nullable=False)
    api_name: Mapped[str] = mapped_column(String(200), nullable=False)
    official_documentation_url: Mapped[str] = mapped_column(String(500), nullable=False)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    auth_type: Mapped[str] = mapped_column(String(120), nullable=False)
    access_status: Mapped[str] = mapped_column(String(40), nullable=False)
    data_categories: Mapped[str] = mapped_column(Text, nullable=False)
    permitted_purpose: Mapped[str] = mapped_column(Text, nullable=False)
    rate_limit: Mapped[str] = mapped_column(String(200), nullable=False)
    last_checked_at: Mapped[str] = mapped_column(String(40), nullable=False)
    owner_department: Mapped[str] = mapped_column(String(200), nullable=False)


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    provider_name: Mapped[str] = mapped_column(String(120), nullable=False)
    scope: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="granted", nullable=False)  # granted | revoked
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
