export type SupportedLanguage = "en" | "kn" | "hi";

export type EligibilityVerdict = "PASS" | "FAIL" | "UNKNOWN";

export type ProgressStatus =
  | "Not Started"
  | "Documents Pending"
  | "Ready to Apply"
  | "Application Submitted (citizen-confirmed)"
  | "Under Review (citizen-confirmed)"
  | "Approved (citizen-confirmed)"
  | "Rejected (citizen-confirmed)";

export interface User {
  id: string;
  name: string;
  email: string;
  role?: string;
  preferred_language: SupportedLanguage;
  consent_given: boolean;
  consent_timestamp?: string;
  created_at: string;
}

export interface CitizenProfile {
  id?: string;
  user_id?: string;
  age?: number | null;
  state?: string | null;
  district?: string | null;
  occupation?: string | null;
  education?: string | null;
  annual_income?: number | null;
  gender?: string | null;
  social_category?: string | null;
  area_type?: string | null;
  bpl_status?: boolean | null;
  owns_cultivable_land?: boolean | null;
  owns_pucca_house?: boolean | null;
  has_existing_lpg?: boolean | null;
  is_income_tax_payer?: boolean | null;
  class12_percentile?: number | null;
  updated_at?: string;
}

export interface EligibilityRule {
  id?: string;
  field_name: string;
  operator: string;
  expected_value: unknown;
  description: string;
  is_mandatory: boolean;
}

export interface RequiredDocument {
  id?: string;
  document_name: string;
  description: string;
  mandatory: boolean;
  obtain_from?: string | null;
}

export interface SchemeSummary {
  id: string;
  name: string;
  description: string;
  category: string;
  government_level: string;
  department: string;
  state_applicability: string[];
  income_limit?: number | null;
  income_summary?: string | null;
  age_min?: number | null;
  age_max?: number | null;
  age_summary?: string | null;
  benefits: string;
  application_deadline?: string | null;
  application_url: string;
  source_url: string;
  last_verified_at: string;
  verification_status: string;
}

export interface SchemeDetail extends SchemeSummary {
  application_process?: string | null;
  rules: EligibilityRule[];
  required_documents: RequiredDocument[];
}

export interface RuleEvaluationDetail {
  field_name: string;
  operator: string;
  expected_value: unknown;
  actual_value: unknown;
  status: EligibilityVerdict;
  description: string;
  is_mandatory: boolean;
}

export interface SchemeEligibilityResult {
  scheme_id: string;
  scheme_name: string;
  category: string;
  government_level: string;
  overall_status: EligibilityVerdict;
  passed_conditions: RuleEvaluationDetail[];
  failed_conditions: RuleEvaluationDetail[];
  unknown_conditions: RuleEvaluationDetail[];
  explanation: string;
  official_notice: string;
  source_url: string;
  application_url: string;
  last_verified_at: string;
}

export interface SourceCitation {
  scheme_id: string;
  scheme_name: string;
  department: string;
  state_applicability: string[];
  source_url: string;
  document_title: string;
  page_number?: number | null;
  last_verified_at: string;
  excerpt?: string | null;
  score?: number | null;
}

export interface AgentStepTrace {
  agent_name: string;
  step_order: number;
  status: string;
  input_summary: Record<string, unknown>;
  output_summary: Record<string, unknown>;
  citations: SourceCitation[];
  warnings: string[];
  execution_time_ms: number;
  created_at?: string;
}

export interface SchemeGuidanceItem {
  scheme_id: string;
  scheme_name: string;
  category: string;
  government_level: string;
  department: string;
  eligibility_status: EligibilityVerdict;
  benefits: string;
  explanation: string;
  passed_conditions: string[];
  failed_conditions: string[];
  unknown_conditions: string[];
  required_documents: RequiredDocument[];
  missing_documents: string[];
  application_steps: string[];
  application_url: string;
  source_url: string;
  last_verified_at: string;
  verification_flag: string;
}

export interface ConnectedPortalItem {
  id: string;
  name: string;
  category: string;
  domain_agent: string;
  government_level: string;
  jurisdiction_code: string;
  department: string;
  official_url: string;
  integration_mode: string;
  source_status: string;
  description: string;
  procedure_steps?: string | null;
  last_verified_at: string;
  relevance_score?: number | null;
}

export interface JurisdictionItem {
  code: string;
  name: string;
  jurisdiction_type: string;
  main_portal_url: string;
  citizen_service_portal_url: string;
  discovery_status: string;
  portal_directory: Array<{ name: string; url: string }>;
}

export interface ApiAdapterEntry {
  id: string;
  provider_name: string;
  api_name: string;
  official_documentation_url: string;
  base_url: string;
  auth_type: string;
  access_status: string;
  runtime_configured: boolean;
  data_categories: string;
  permitted_purpose: string;
  rate_limit: string;
  last_checked_at: string;
  owner_department: string;
}

export interface ConsentItem {
  id: string;
  provider_name: string;
  scope: string;
  status: string;
  created_at: string;
  revoked_at?: string | null;
}

export interface AgentRunResponse {
  run_id: string;
  status: string;
  language: string;
  llm_provider_used: string;
  intent: string;
  extracted_profile: Record<string, unknown>;
  missing_information: string[];
  follow_up_questions: string[];
  quick_replies?: string[];
  needs_clarification: boolean;
  recommendations: SchemeGuidanceItem[];
  connected_portals?: ConnectedPortalItem[];
  service_guides?: Array<{
    id: string;
    title: string;
    department: string;
    jurisdiction: string;
    direct_answer: string;
    required_documents?: string[];
    steps?: string[];
    eligibility_conditions?: string[];
    fees_and_timeline?: string;
    status_check_guide?: string;
    official_links?: Array<{ label: string; url: string }>;
    notes?: string[];
    source_url: string;
    last_verified_at: string;
  }>;
  roadmap_summary: string;
  uncertainties: string[];
  citations: SourceCitation[];
  verification_summary: Record<string, unknown>;
  traces: AgentStepTrace[];
  total_execution_time_ms: number;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  language: string;
  run_id?: string | null;
  structured_payload?: Partial<AgentRunResponse> | null;
  created_at: string;
}

export interface UploadedDocument {
  id: string;
  filename: string;
  content_type: string;
  file_size_bytes: number;
  document_type: string;
  extracted_text: string;
  extracted_fields: Record<string, unknown>;
  ocr_engine: string;
  verification_disclaimer?: string;
  created_at: string;
}

export interface DocumentAnalyzeResponse {
  document_id?: string | null;
  scheme_id: string;
  scheme_name: string;
  completeness_percentage: number;
  matched_requirements: string[];
  missing_requirements: string[];
  warnings: string[];
  feedback: string;
  verification_disclaimer: string;
}

export interface RecommendationItem {
  id: string;
  scheme_id: string;
  scheme_name: string;
  category: string;
  government_level: string;
  department: string;
  eligibility_status: EligibilityVerdict;
  explanation: string;
  matched_rules: Record<string, unknown>;
  citations: Array<Record<string, unknown>>;
  is_saved: boolean;
  application_url: string;
  source_url: string;
  last_verified_at: string;
  created_at: string;
}

export interface ProgressItem {
  id: string;
  scheme_id: string;
  scheme_name: string;
  category: string;
  application_url: string;
  status: ProgressStatus;
  notes?: string | null;
  status_disclaimer: string;
  updated_at: string;
}

export interface DemoScenario {
  id: string;
  title: string;
  citizen_persona: string;
  prompt: string;
  profile: Record<string, unknown>;
  expected_schemes: string[];
  expected_behavior: string;
}

export type NotificationFrequency = "immediate" | "daily_digest" | "weekly_digest";

export interface NotificationPreference {
  id: string;
  user_id: string;
  email_enabled: boolean;
  new_scheme_alerts: boolean;
  scheme_update_alerts: boolean;
  deadline_reminders: boolean;
  incomplete_application_reminders: boolean;
  preferred_frequency: NotificationFrequency;
  email_provider_configured: boolean;
  email_provider: string;
  updated_at: string;
}

export interface NotificationLogItem {
  id: string;
  user_id: string;
  scheme_id?: string | null;
  scheme_name?: string | null;
  application_progress_id?: string | null;
  notification_type: string;
  subject: string;
  summary_text: string;
  delivery_status: string;
  provider_name?: string | null;
  provider_message_id?: string | null;
  error_message?: string | null;
  retry_count: number;
  max_retries: number;
  is_read: boolean;
  sent_at?: string | null;
  created_at: string;
}

export interface SchemeUpdateItem {
  id: string;
  scheme_id?: string | null;
  scheme_name: string;
  update_type: string;
  previous_data: Record<string, unknown>;
  updated_data: Record<string, unknown>;
  source_url: string;
  published_at?: string | null;
  verification_status: string;
  detected_at: string;
  verified_at?: string | null;
  reviewer_notes?: string | null;
}

export interface ScheduledReminderItem {
  id: string;
  user_id: string;
  scheme_id: string;
  scheme_name?: string | null;
  application_url?: string | null;
  application_progress_id?: string | null;
  application_status?: string | null;
  reminder_type: string;
  scheduled_at: string;
  status: string;
  dismissed_at?: string | null;
  sent_at?: string | null;
  created_at: string;
}

export interface NotificationCenterData {
  unread_count: number;
  recent_notifications: NotificationLogItem[];
  new_scheme_alerts: SchemeUpdateItem[];
  upcoming_deadlines: Array<{
    scheme_id: string;
    scheme_name: string;
    application_close_date?: string | null;
    application_deadline?: string | null;
    deadline_timezone: string;
    deadline_extended: boolean;
    application_url: string;
    last_verified_at: string;
  }>;
  incomplete_reminders: ScheduledReminderItem[];
  preferences: NotificationPreference;
}

export interface TestEmailResult {
  is_test_email: boolean;
  delivered: boolean;
  delivery_status: string;
  provider_name: string;
  provider_configured: boolean;
  provider_message_id?: string | null;
  message: string;
  preview_html?: string | null;
  preview_text?: string | null;
  notification: NotificationLogItem;
}
