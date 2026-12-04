# SEVA SETU AI

### One Citizen. Every Service. One Intelligent Platform.
*Bridging Citizens to Government Services Through AI.*

SEVA SETU AI is a full-stack Agentic AI citizen service intelligence platform for India. Citizens describe their real-world situation in natural language (English, Kannada, or Hindi), and a six-agent LangGraph supervisor retrieves verified Central and State scheme information via Qdrant RAG, evaluates deterministic eligibility rules, generates personalized document checklists, runs OCR document readiness checks, and provides traceable citations to official government portals.

---

## Core Architecture & Four-Member Team Boundaries

| Team Role | Owned Modules | Key Directories / Files |
|---|---|---|
| **Member 1 – Frontend Engineer** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, 12-page GovTech SaaS UI, Multilingual UI (`en`/`kn`/`hi`) | `frontend/src/pages/`, `frontend/src/components/`, `frontend/src/i18n/`, `frontend/src/api/` |
| **Member 2 – Backend Engineer** | FastAPI REST APIs, JWT Auth & scrypt password hashing, SQLAlchemy 2.0 ORM, PostgreSQL/Supabase + Alembic | `backend/app/api/routes/`, `backend/app/core/`, `backend/app/db/`, `backend/alembic/` |
| **Member 3 – Agentic AI Engineer** | LangGraph 6-Agent Supervisor, conditional routing, Qdrant semantic RAG retrieval, deterministic Python eligibility engine | `backend/app/agents/`, `backend/app/services/eligibility_engine.py`, `backend/app/rag/` |
| **Member 4 – Data, OCR & Integration** | 19 verified Central & Karnataka schemes, Tesseract/Vision OCR pipeline, PDF extraction, automated test suite | `data/schemes/verified_schemes.json`, `data/demo_scenarios.json`, `backend/app/services/ocr_service.py`, `backend/tests/` |

---

## Quick Start (Local Development)

### 1. Environment Configuration
```bash
cp .env.example .env
```
- **Database**: Leave `DATABASE_URL=sqlite:///./sevasetu_dev.db` for instant local development, or paste your PostgreSQL / Supabase URI (`postgresql://...` or `postgres://...`) into `.env` — [config.py](file:///Users/varun/Desktop/SEVASETU%20AI/backend/app/core/config.py) automatically normalizes it to `postgresql+psycopg://` with `sslmode=require` and PgBouncer pooler compatibility.
- **LLM Provider**: Add `GROQ_API_KEY=...` in `.env` for Groq (`qwen/qwen3.8-27b` via `GROQ_BASE_URL`), or optionally `GEMINI_API_KEY=...` for Google Gemini (`gemini-2.5-flash` fallback). Without an API key, SEVA SETU AI automatically checks local Ollama (`http://localhost:11434`) and falls back transparently to its deterministic multilingual NLP extractor (`deterministic-nlp-fallback`).
- **Qdrant Vector Store**: Leave `QDRANT_URL` empty to use embedded local Qdrant persistence (`backend/qdrant_storage`), or set `QDRANT_URL` + `QDRANT_API_KEY` for Qdrant Cloud.
- **OCR Engine**: Install Tesseract OCR (`brew install tesseract` on macOS or `apt-get install tesseract-ocr` on Linux). On macOS, if `tesseract` is not installed, SEVA SETU AI automatically uses built-in Apple Vision OCR (`VNRecognizeTextRequest`) alongside `pypdf` + `pypdfium2`.
- **Smart Email Notifications & Monitoring Scheduler**: Set `EMAIL_PROVIDER` (`resend`, `brevo`, or `smtp`), `EMAIL_API_KEY` (or `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD`), `EMAIL_FROM_ADDRESS`, `FRONTEND_URL`, `BACKEND_URL`, and optional `ADMIN_EMAILS` in `.env`. Without external email credentials, notifications remain honestly logged in-app (`skipped_unconfigured`) without faking external delivery. APScheduler runs deadline and scheme monitoring checks automatically when `ENABLE_BACKGROUND_SCHEDULER=true`.

### 2. Backend Setup & Database Migrations
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run Alembic database migrations
alembic upgrade head

# Optional standalone seeding & RAG indexing (also runs automatically on FastAPI startup)
python scripts/seed_db.py
python scripts/ingest_rag.py

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Running Automated Tests
```bash
# Backend unit, RAG, multi-agent, OCR, Alembic, and edge-case tests
backend/.venv/bin/pytest backend/tests -v

# Frontend TypeScript check & production build
npm --prefix frontend run build
```

---

## Key REST API Endpoints

- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- **Citizen**: `GET /api/citizen/profile`, `PUT /api/citizen/profile`, `DELETE /api/citizen/account`
- **Chat**: `POST /api/chat`, `POST /api/chat/stream`, `GET /api/chat/history`
- **Schemes**: `GET /api/schemes`, `GET /api/schemes/search`, `GET /api/schemes/{id}`
- **Eligibility**: `POST /api/eligibility/check`
- **Multi-Agent & Inspector**: `POST /api/agents/run`, `GET /api/agents/runs`, `GET /api/agents/{run_id}`, `GET /api/agents/{run_id}/trace`
- **Documents (OCR)**: `GET /api/documents`, `POST /api/documents/upload`, `POST /api/documents/analyze`, `DELETE /api/documents/{id}`
- **Recommendations & Progress**: `GET /api/recommendations`, `POST /api/recommendations/save`, `GET /api/progress`, `POST /api/progress`, `PUT /api/progress/{id}`
- **System**: `GET /api/health`, `GET /api/dashboard`, `GET /api/demo-scenarios`, `GET /api/translation/status`

---

## Deployment Configuration

- **Frontend (Vercel)**: Deploy `frontend/` with `frontend/vercel.json`. Set `VITE_API_BASE_URL` to your deployed backend URL.
- **Backend (Render)**: Deploy using `render.yaml` and `backend/Dockerfile` (includes `tesseract-ocr`). Configure `DATABASE_URL` (Supabase PostgreSQL), `QDRANT_URL`, `QDRANT_API_KEY`, `GROQ_API_KEY` (or optional `GEMINI_API_KEY`), `SECRET_KEY`, and `CORS_ORIGINS`.
- **Full Local Stack via Docker**: Run `docker compose up --build` using `docker-compose.yml` (starts PostgreSQL 16, Qdrant, and FastAPI backend).

---

## Responsible AI & Security Guardrails

- **No Hallucinated Schemes or Links**: Every scheme in `data/schemes/verified_schemes.json` carries a verified official portal URL and verification date (`2026-12-04`). The Verification Agent rejects candidates missing supporting evidence.
- **No Inferred Eligibility**: Missing attributes evaluate strictly to `UNKNOWN`, never `PASS`.
- **No Fake Verification**: OCR extracts text for checklist readiness only and never claims official authentication. Progress statuses (`Application Submitted (citizen-confirmed)`, etc.) are explicitly citizen-confirmed.
- **Privacy First**: Passwords are hashed with salted `scrypt`; no Aadhaar or bank details are required; citizens can purge uploaded documents (`DELETE /api/documents/{id}`) or delete their entire account (`DELETE /api/citizen/account`).
