from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class AgentTraceRecord(TypedDict):
    agent_name: str
    step_order: int
    status: str
    input_summary: Dict[str, Any]
    output_summary: Dict[str, Any]
    citations: List[Dict[str, Any]]
    warnings: List[str]
    execution_time_ms: float


class SevaSetuAgentState(TypedDict, total=False):
    # Input
    run_id: str
    user_id: Optional[str]
    user_message: str
    normalized_message: str
    language: str
    existing_profile: Dict[str, Any]
    uploaded_doc_names: List[str]
    conversation_history: List[Dict[str, Any]]

    # LLM metadata
    llm_provider_used: str

    # Agent 1: Intent Agent outputs
    intent: str
    target_categories: List[str]
    target_service_id: Optional[str]
    named_scheme_id: Optional[str]
    follow_up_focus: Optional[str]  # fee | link | status | documents | apply | None
    include_welfare_schemes: bool
    extracted_profile: Dict[str, Any]
    missing_information: List[str]
    follow_up_questions: List[str]
    quick_replies: List[str]
    needs_clarification: bool
    unsupported_request: bool
    search_query: str

    # Agent 2: Discovery Agent outputs
    discovered_schemes: List[Dict[str, Any]]
    discovered_portals: List[Dict[str, Any]]
    discovered_services: List[Dict[str, Any]]
    retrieved_chunks: List[Dict[str, Any]]
    citations: List[Dict[str, Any]]

    # Agent 3: Eligibility Agent outputs
    eligibility_results: List[Dict[str, Any]]

    # Agent 4: Document Agent outputs
    document_checklists: Dict[str, Dict[str, Any]]

    # Agent 5: Verification Agent outputs
    verified_scheme_ids: List[str]
    verified_portals: List[Dict[str, Any]]
    verified_services: List[Dict[str, Any]]
    rejected_claims: List[Dict[str, Any]]
    verification_summary: Dict[str, Any]

    # Agent 6: Guidance Agent outputs
    final_recommendations: List[Dict[str, Any]]
    connected_portals: List[Dict[str, Any]]
    service_guides: List[Dict[str, Any]]
    roadmap_summary: str
    uncertainties: List[str]

    # Observability / Agent Inspector trace log
    traces: List[AgentTraceRecord]
    errors: List[str]
