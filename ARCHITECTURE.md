# SEVA SETU AI — System Architecture

## 1. Multi-Agent LangGraph Orchestration

The Supervisor graph (`backend/app/agents/supervisor.py`) coordinates six specialized agents exchanging typed `SevaSetuAgentState` payloads:

```mermaid
flowchart LR
    START([Citizen Request]) --> Intent["1. Intent Agent"]
    Intent -->|Missing Core Context| Guidance["6. Guidance Agent (Clarification)"]
    Intent -->|Sufficient Context| Discovery["2. Scheme Discovery Agent (Qdrant RAG)"]
    Discovery -->|No Evidence Found| GuidanceEmpty["6. Guidance Agent (Insufficient Evidence)"]
    Discovery -->|Schemes Retrieved| Eligibility["3. Eligibility Agent (Deterministic Python)"]
    Eligibility --> Document["4. Document Agent"]
    Document --> Verification["5. Verification Agent"]
    Verification --> GuidanceFinal["6. Guidance Agent (Action Roadmap)"]
    Guidance --> END([Response + Inspector Traces])
    GuidanceEmpty --> END
    GuidanceFinal --> END
```

### Agent Responsibilities
1. **Intent Agent (`intent_agent.py`)**: Uses Groq (`qwen/qwen3.8-27b`) / optional Gemini fallback / Ollama / deterministic multilingual NLP to extract `intent`, `target_categories`, `age`, `state`, `district`, `occupation`, `education`, `annual_income`, and explicit boolean flags. Flags missing core attributes (`needs_clarification=True`) and produces follow-up questions in English, Kannada, or Hindi.
2. **Scheme Discovery Agent (`discovery_agent.py`)**: Queries Qdrant (`retrieve_scheme_evidence`) with metadata filters (`state_applicability`, `category`) and prioritizes `.gov.in` / `.nic.in` sources.
3. **Eligibility Agent (`eligibility_agent.py`)**: Executes deterministic Python rule evaluation (`PASS` / `FAIL` / `UNKNOWN`) comparing normalized profile data against `EligibilityRule` rows. Never infers missing fields.
4. **Document Agent (`document_agent.py`)**: Loads verified `RequiredDocument` lists per eligible/pending scheme, cross-checks uploaded citizen documents, and lists official issuing authorities (`obtain_from`).
5. **Verification Agent (`verification_agent.py`)**: Audits every candidate recommendation for supporting official citations (`source_url`, `application_url`, Qdrant chunks) and checks date freshness (`last_verified_at`), rejecting ungrounded recommendations.
6. **Guidance Agent (`guidance_agent.py`)**: Combines verified results into a grounded citizen action roadmap, uncertainties summary, and official application links.

Every node appends a structured `AgentTraceRecord` (step order, status, input/output summaries, citations, warnings, and latency in ms) persisted to `agent_executions` for **Agent Inspector Mode**.

---

## 2. RAG Knowledge Engine (`backend/app/rag/`)

- **Ingestion (`ingest.py`)**: Reads curated schemes (`data/schemes/verified_schemes.json`) and optional PDF/MD/TXT files in `data/documents/`, neutralizes prompt-injection directives (`chunker.py`), and splits text into bounded overlapping chunks retaining metadata (`scheme_id`, `scheme_name`, `department`, `category`, `government_level`, `state_applicability`, `source_url`, `document_title`, `page_number`, `last_verified_at`).
- **Multilingual Embeddings (`embeddings.py`)**: Uses Gemini `text-embedding-004` when `GEMINI_API_KEY` is configured, or a deterministic 384-d multilingual character n-gram + Kannada/Hindi concept-bridged vector embedder locally.
- **Vector Store (`qdrant_store.py`)**: Connects to Qdrant Cloud (`QDRANT_URL` + `QDRANT_API_KEY`) or local embedded Qdrant (`QDRANT_LOCAL_PATH`) with metadata filtering (`MatchAny` on `state_applicability`, `MatchValue` on `category` / `government_level`).

---

## 3. Relational Database Schema (`backend/app/db/models.py`)

Managed via SQLAlchemy 2.0 + Alembic (`backend/alembic/versions/0001_initial_schema.py`):
- `users` (hashed password via salted `scrypt`, consent tracking, preferred language)
- `citizen_profiles` (demographics & non-sensitive socio-economic attributes)
- `schemes`, `eligibility_rules`, `required_documents`
- `recommendations` (saved/recommended schemes with rule outcomes & citations)
- `application_progress` (citizen-confirmed statuses & notes)
- `agent_executions` (per-run, per-agent execution trace logs)
- `chat_messages` & `uploaded_documents`

---

## 4. Document Intelligence & Security (`backend/app/services/ocr_service.py`)

- Validates file extension (`.pdf`, `.jpg`, `.jpeg`, `.png`), MIME type, magic bytes (`%PDF-`, Pillow image verification), and size (`<= 10 MB`).
- Extracts text via `pypdf` for digital PDFs, `pypdfium2` + `pytesseract` (Tesseract OCR) for images/scanned PDFs, and automatic Apple Vision OCR fallback on macOS if `tesseract` binary is not installed.
- Masks accidental 12-digit numeric identifiers (`XXXX-XXXX-1234`), sanitizes prompt-injection phrases, allows citizen field corrections, and supports immediate temporary file deletion via `DELETE /api/documents/{id}`.
