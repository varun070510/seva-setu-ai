# SEVA SETU AI — Hackathon Demo Walkthrough

Follow these steps to demonstrate the complete end-to-end citizen journey across all modules.

## Pre-Flight Check
1. Ensure the backend is running on `http://localhost:8000` (`uvicorn app.main:app --reload --port 8000`).
2. Ensure the frontend is running on `http://localhost:5173` (`npm run dev`).
3. Verify system readiness at `http://localhost:5173/settings` (or `GET /api/health`): confirm 19 verified schemes and Qdrant knowledge chunks are loaded.

---

## Demo Flow

### 1. Citizen Registration with Explicit Consent (`/auth`)
- Register a synthetic citizen account (e.g., `Aarav Kumar`, `aarav@demo.in`), select preferred language (`English`, `ಕನ್ನಡ`, or `हिन्दी`), and check the explicit data consent box.

### 2. Missing Information Conditional Routing (`/assistant`)
- Click **"Test Missing Info: 'I need a scholarship.'"**
- Observe the **Intent Agent** detects missing `state`, `education`, and `annual_income` and routes directly to **Guidance Agent** clarification questions rather than guessing.

### 3. Five Verified Citizen Scenarios (`/assistant`)
Run any of the 5 one-click scenarios on `/assistant`:
1. **Engineering Student (Karnataka, ₹1.5L income)**: Matches *PM-USP Central Sector Scheme* and *Karnataka Vidyasiri & Post-Matric Scholarship (SSP)*; explicitly marks `class12_percentile` and exact OBC sub-category as `UNKNOWN` to verify.
2. **Farmer (Mandya, Karnataka, 2 acres, non-taxpayer)**: Matches *PM-KISAN*, *PMFBY*, and *Kisan Credit Card* with deterministic `PASS` verdicts.
3. **Unemployed Graduate (Karnataka, age 23)**: Matches *PMKVY 4.0*, *NAPS*, *Yuva Nidhi (Karnataka)*, and *PMEGP*.
4. **Low-Income Rural Woman (BPL, ₹90,000, no pucca house/LPG)**: Matches *Gruha Lakshmi (Karnataka)*, *Pradhan Mantri Ujjwala Yojana*, *Ayushman Bharat PM-JAY*, and *PMAY-Gramin*.
5. **Senior Citizen (age 72, BPL, ₹1.0L income)**: Matches *IGNOAPS*, *Rashtriya Vayoshri Yojana*, and *Ayushman Bharat PM-JAY (70+ tier)*.

### 4. Agent Inspector Mode (`/inspector`)
- Click **"Inspect 6-Agent Trace"** directly from any assistant response (or open `/inspector`).
- Inspect the 6-node visual workflow (`Intent` → `Discovery` → `Eligibility` → `Document` → `Verification` → `Guidance`), per-agent timing in ms, structured input/output JSON, Qdrant citations, and warnings.

### 5. Document Intelligence OCR & Completeness (`/documents`)
- Upload the generated synthetic sample certificate at `data/documents/samples/sample_income_certificate.png`.
- Review raw extracted OCR text, verify/edit the parsed `annual_income` (`150000`) and `state` (`Karnataka`), compare against *PM-USP Central Sector Scheme*, view matched/missing requirements, and test instant deletion (`Trash` button -> purges temp file).

### 6. Citizen Progress Tracker & Dashboard (`/tracker`, `/dashboard`)
- Add a scheme in `/tracker`, update status from `Documents Pending` to `Application Submitted (citizen-confirmed)`, add notes, and review the live analytics charts on `/dashboard`.
