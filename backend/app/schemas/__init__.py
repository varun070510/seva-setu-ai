from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


SupportedLanguage = Literal["en", "kn", "hi"]
EligibilityVerdict = Literal["PASS", "FAIL", "UNKNOWN"]
ProgressStatus = Literal[
    "Not Started",
    "Documents Pending",
    "Ready to Apply",
    "Application Submitted (citizen-confirmed)",
    "Under Review (citizen-confirmed)",
    "Approved (citizen-confirmed)",
    "Rejected (citizen-confirmed)",
]


# ---------------------------------------------------------------------------
# Auth & Citizen Profile
# ---------------------------------------------------------------------------
class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    preferred_language: SupportedLanguage = "en"
    consent_given: bool = Field(
        ...,
        description="Explicit citizen consent to store profile and scheme recommendations.",
    )


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    role: str = "citizen"
    preferred_language: str
    consent_given: bool
    consent_timestamp: Optional[datetime] = None
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class CitizenProfileUpdate(BaseModel):
    age: Optional[int] = Field(None, ge=0, le=120)
    state: Optional[str] = Field(None, max_length=80)
    district: Optional[str] = Field(None, max_length=80)
    occupation: Optional[str] = Field(None, max_length=80)
    education: Optional[str] = Field(None, max_length=80)
    annual_income: Optional[int] = Field(None, ge=0)
    gender: Optional[str] = Field(None, max_length=20)
    social_category: Optional[str] = Field(None, max_length=40)
    area_type: Optional[str] = Field(None, max_length=20)
    bpl_status: Optional[bool] = None
    owns_cultivable_land: Optional[bool] = None
    owns_pucca_house: Optional[bool] = None
    has_existing_lpg: Optional[bool] = None
    is_income_tax_payer: Optional[bool] = None
    class12_percentile: Optional[float] = Field(None, ge=0, le=100)
    preferred_language: Optional[SupportedLanguage] = None


class CitizenProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    user_id: Optional[str] = None
    age: Optional[int] = None
    state: Optional[str] = None
    district: Optional[str] = None
    occupation: Optional[str] = None
    education: Optional[str] = None
    annual_income: Optional[int] = None
    gender: Optional[str] = None
    social_category: Optional[str] = None
    area_type: Optional[str] = None
    bpl_status: Optional[bool] = None
    owns_cultivable_land: Optional[bool] = None
    owns_pucca_house: Optional[bool] = None
    has_existing_lpg: Optional[bool] = None
    is_income_tax_payer: Optional[bool] = None
    class12_percentile: Optional[float] = None
    updated_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Schemes & Eligibility
# ---------------------------------------------------------------------------
class EligibilityRuleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    field_name: str
    operator: str
    expected_value: Any
    description: str
    is_mandatory: bool = True


class RequiredDocumentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    document_name: str
    description: str
    mandatory: bool = True
    obtain_from: Optional[str] = None


class SchemeSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    category: str
    government_level: str
    department: str
    state_applicability: List[str]
    income_limit: Optional[int] = None
    income_summary: Optional[str] = None
    age_min: Optional[int] = None
    age_max: Optional[int] = None
    age_summary: Optional[str] = None
    benefits: str
    application_deadline: Optional[str] = None
    application_open_date: Optional[datetime] = None
    application_close_date: Optional[datetime] = None
    deadline_verified: bool = False
    deadline_timezone: str = "Asia/Kolkata"
    deadline_extended: bool = False
    application_url: str
    source_url: str
    last_verified_at: str
    verification_status: str


class SchemeDetailResponse(SchemeSummaryResponse):
    application_process: Optional[str] = None
    rules: List[EligibilityRuleSchema] = Field(default_factory=list)
    required_documents: List[RequiredDocumentSchema] = Field(default_factory=list)


class RuleEvaluationDetail(BaseModel):
    field_name: str
    operator: str
    expected_value: Any
    actual_value: Any = None
    status: EligibilityVerdict
    description: str
    is_mandatory: bool = True


class EligibilityCheckRequest(BaseModel):
    scheme_id: Optional[str] = None
    profile: CitizenProfileUpdate


class SchemeEligibilityResult(BaseModel):
    scheme_id: str
    scheme_name: str
    category: str
    government_level: str
    overall_status: EligibilityVerdict
    passed_conditions: List[RuleEvaluationDetail] = Field(default_factory=list)
    failed_conditions: List[RuleEvaluationDetail] = Field(default_factory=list)
    unknown_conditions: List[RuleEvaluationDetail] = Field(default_factory=list)
    explanation: str
    official_notice: str = (
        "Deterministic pre-check only. Final eligibility and approval rest strictly with the competent government authority."
    )
    source_url: str
    application_url: str
    last_verified_at: str


# ---------------------------------------------------------------------------
# Citations & Multi-Agent System
# ---------------------------------------------------------------------------
class SourceCitation(BaseModel):
    scheme_id: str
    scheme_name: str
    department: str
    state_applicability: List[str]
    source_url: str
    document_title: str
    page_number: Optional[int] = None
    last_verified_at: str
    excerpt: Optional[str] = None
    score: Optional[float] = None


class AgentStepTrace(BaseModel):
    agent_name: str
    step_order: int
    status: str
    input_summary: Dict[str, Any] = Field(default_factory=dict)
    output_summary: Dict[str, Any] = Field(default_factory=dict)
    citations: List[SourceCitation] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    execution_time_ms: float
    created_at: Optional[datetime] = None


class AgentRunRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    language: SupportedLanguage = "en"
    profile_override: Optional[CitizenProfileUpdate] = None
    session_id: str = "default"
    save_recommendations: bool = True
    conversation_history: List[Dict[str, Any]] = Field(default_factory=list)


class SchemeGuidanceItem(BaseModel):
    scheme_id: str
    scheme_name: str
    category: str
    government_level: str
    department: str
    eligibility_status: EligibilityVerdict
    benefits: str
    explanation: str
    passed_conditions: List[str] = Field(default_factory=list)
    failed_conditions: List[str] = Field(default_factory=list)
    unknown_conditions: List[str] = Field(default_factory=list)
    required_documents: List[RequiredDocumentSchema] = Field(default_factory=list)
    missing_documents: List[str] = Field(default_factory=list)
    application_steps: List[str] = Field(default_factory=list)
    application_url: str
    source_url: str
    last_verified_at: str
    verification_flag: str = "verified"


class ConnectedPortalItem(BaseModel):
    id: str
    name: str
    category: str
    domain_agent: str
    government_level: str
    jurisdiction_code: str
    department: str
    official_url: str
    integration_mode: str
    source_status: str
    description: str
    procedure_steps: Optional[str] = None
    last_verified_at: str
    relevance_score: Optional[float] = None


class AgentRunResponse(BaseModel):
    run_id: str
    status: str
    language: str
    llm_provider_used: str
    intent: str
    extracted_profile: Dict[str, Any]
    missing_information: List[str]
    follow_up_questions: List[str]
    quick_replies: List[str] = Field(default_factory=list)
    needs_clarification: bool
    recommendations: List[SchemeGuidanceItem]
    connected_portals: List[ConnectedPortalItem] = Field(default_factory=list)
    service_guides: List[Dict[str, Any]] = Field(default_factory=list)
    roadmap_summary: str
    uncertainties: List[str]
    citations: List[SourceCitation]
    verification_summary: Dict[str, Any]
    traces: List[AgentStepTrace]
    total_execution_time_ms: float


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = "default"
    language: SupportedLanguage = "en"
    profile_override: Optional[CitizenProfileUpdate] = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    role: str
    content: str
    language: str
    run_id: Optional[str] = None
    structured_payload: Optional[Dict[str, Any]] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Document Intelligence (OCR)
# ---------------------------------------------------------------------------
class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    content_type: str
    file_size_bytes: int
    document_type: str
    extracted_text: str
    extracted_fields: Dict[str, Any]
    ocr_engine: str
    verification_disclaimer: str = (
        "OCR extracts text for citizen convenience only. It does NOT authenticate or officially verify any government document."
    )
    created_at: datetime


class DocumentAnalyzeRequest(BaseModel):
    document_id: Optional[str] = None
    scheme_id: str
    corrected_fields: Optional[Dict[str, Any]] = None
    available_document_names: Optional[List[str]] = None


class DocumentAnalyzeResponse(BaseModel):
    document_id: Optional[str] = None
    scheme_id: str
    scheme_name: str
    completeness_percentage: float
    matched_requirements: List[str]
    missing_requirements: List[str]
    warnings: List[str]
    feedback: str
    verification_disclaimer: str = (
        "Document completeness check is advisory only. OCR does NOT authenticate official documents."
    )


# ---------------------------------------------------------------------------
# Recommendations & Progress Tracker
# ---------------------------------------------------------------------------
class RecommendationSaveRequest(BaseModel):
    scheme_id: str
    eligibility_status: EligibilityVerdict = "UNKNOWN"
    explanation: str = ""
    is_saved: bool = True


class RecommendationResponse(BaseModel):
    id: str
    scheme_id: str
    scheme_name: str
    category: str
    government_level: str
    department: str
    eligibility_status: str
    explanation: str
    matched_rules: Dict[str, Any] = Field(default_factory=dict)
    citations: List[Any] = Field(default_factory=list)
    is_saved: bool
    application_url: str
    source_url: str
    last_verified_at: str
    created_at: datetime


class ProgressCreateRequest(BaseModel):
    scheme_id: str
    status: ProgressStatus = "Not Started"
    notes: Optional[str] = Field(None, max_length=1500)


class ProgressUpdateRequest(BaseModel):
    status: ProgressStatus
    notes: Optional[str] = Field(None, max_length=1500)


class ProgressResponse(BaseModel):
    id: str
    scheme_id: str
    scheme_name: str
    category: str
    application_url: str
    status: str
    notes: Optional[str] = None
    status_disclaimer: str = (
        "All submitted/review/approved/rejected statuses are citizen-confirmed self-tracking entries, not live government portal feeds."
    )
    updated_at: datetime


# ---------------------------------------------------------------------------
# Smart Notifications, Scheme Monitoring & Application Reminders
# ---------------------------------------------------------------------------
NotificationFrequency = Literal["immediate", "daily_digest", "weekly_digest"]


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    email_enabled: bool
    new_scheme_alerts: bool
    scheme_update_alerts: bool
    deadline_reminders: bool
    incomplete_application_reminders: bool
    preferred_frequency: NotificationFrequency = "immediate"
    email_provider_configured: bool = False
    email_provider: str = ""
    updated_at: datetime


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: Optional[bool] = None
    new_scheme_alerts: Optional[bool] = None
    scheme_update_alerts: Optional[bool] = None
    deadline_reminders: Optional[bool] = None
    incomplete_application_reminders: Optional[bool] = None
    preferred_frequency: Optional[NotificationFrequency] = None


class NotificationLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    scheme_id: Optional[str] = None
    scheme_name: Optional[str] = None
    application_progress_id: Optional[str] = None
    notification_type: str
    subject: str
    summary_text: str = ""
    delivery_status: str
    provider_name: Optional[str] = None
    provider_message_id: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    is_read: bool = False
    sent_at: Optional[datetime] = None
    created_at: datetime


class ScheduledReminderItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    scheme_id: str
    scheme_name: Optional[str] = None
    application_url: Optional[str] = None
    application_progress_id: Optional[str] = None
    application_status: Optional[str] = None
    reminder_type: str
    scheduled_at: datetime
    status: str
    dismissed_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: datetime


class SchemeUpdateItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scheme_id: Optional[str] = None
    scheme_name: str
    update_type: str
    previous_data: Dict[str, Any] = Field(default_factory=dict)
    updated_data: Dict[str, Any] = Field(default_factory=dict)
    source_url: str
    published_at: Optional[str] = None
    verification_status: str
    detected_at: datetime
    verified_at: Optional[datetime] = None
    reviewer_notes: Optional[str] = None


class NotificationCenterResponse(BaseModel):
    unread_count: int
    recent_notifications: List[NotificationLogItem] = Field(default_factory=list)
    new_scheme_alerts: List[SchemeUpdateItem] = Field(default_factory=list)
    upcoming_deadlines: List[Dict[str, Any]] = Field(default_factory=list)
    incomplete_reminders: List[ScheduledReminderItem] = Field(default_factory=list)
    preferences: NotificationPreferenceResponse


class TestEmailResponse(BaseModel):
    is_test_email: bool = True
    delivered: bool
    delivery_status: str
    provider_name: str
    provider_configured: bool
    provider_message_id: Optional[str] = None
    message: str
    preview_html: Optional[str] = None
    preview_text: Optional[str] = None
    notification: NotificationLogItem


class SchemeUpdateVerifyRequest(BaseModel):
    verification_status: Literal["VERIFIED", "REJECTED"]
    reviewer_notes: Optional[str] = Field(None, max_length=1000)


class SchemeMonitorRunRequest(BaseModel):
    urls: Optional[List[str]] = None
    candidates: Optional[List[Dict[str, Any]]] = None
