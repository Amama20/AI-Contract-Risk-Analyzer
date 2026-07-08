# ⚖️ AI-Powered Contract & Legal Document Risk Analyzer

**Teyzix Core Internship — Task ID: AI-3**

A production-ready AI system that automatically analyzes uploaded contracts and
legal documents, identifies clauses, detects risks with explainable confidence
scores, generates executive summaries, supports natural-language semantic
search, and exports professional risk reports (PDF/DOCX).

---

## 1. Architecture Overview

```
contract-risk-analyzer/
├── backend/                     FastAPI application (REST API + AI pipeline)
│   ├── app/
│   │   ├── main.py              App entrypoint, CORS, global error handling
│   │   ├── config.py            Environment-driven settings
│   │   ├── database.py          SQLAlchemy engine/session
│   │   ├── models.py            ORM models (User, Document, Analysis, RiskFinding...)
│   │   ├── schemas.py           Pydantic I/O contracts
│   │   ├── security.py          JWT auth + role-based access control (RBAC)
│   │   ├── routers/             Thin HTTP controllers
│   │   │   ├── auth.py          Register / login / profile
│   │   │   ├── documents.py     Upload / list / delete documents
│   │   │   ├── analysis.py      Orchestrates the full AI pipeline
│   │   │   ├── search.py        Semantic search endpoint
│   │   │   ├── dashboard.py     AI insights dashboard stats
│   │   │   ├── reports.py       PDF/DOCX report downloads
│   │   │   └── admin.py         User management, stats, logs
│   │   └── services/            AI / business logic layer
│   │       ├── document_processor.py   Secure upload validation + text extraction
│   │       ├── nlp_pipeline.py         spaCy entity extraction (dates, orgs, money)
│   │       ├── llm_service.py          Multi-provider LLM integration + prompt templates
│   │       ├── summarizer.py           Field extraction & summarization (LLM + fallback)
│   │       ├── risk_detector.py        Rule-based + LLM-explained risk detection
│   │       ├── vector_store.py         ChromaDB semantic search / RAG
│   │       └── report_generator.py     PDF (reportlab) & DOCX (python-docx) reports
│   ├── requirements.txt
│   └── .env.example
├── frontend/                    Streamlit UI (professional legal-tech theme)
│   ├── app.py                   Multi-page app: auth, upload, dashboard, admin...
│   ├── style.css                Custom theme (forest green / serif headings)
│   └── utils/api_client.py      REST client wrapper
├── sample_documents/            3 sample contracts for testing (NDA, MSA, Lease)
├── storage/                     Uploaded files, generated reports, vector DB (gitignored)
├── docker-compose.yml           One-command deployment (backend + frontend)
├── Dockerfile.backend / .frontend
├── run_backend.sh / run_frontend.sh   Local dev convenience scripts
└── README.md
```

**Design principle:** the HTTP layer (`routers/`) never contains business logic —
it validates input, calls a `service`, and returns a schema. This keeps the
codebase modular, testable, and easy to extend (Modular Architecture requirement).

---

## 2. AI / NLP Pipeline

1. **Document Processing** — validates file type/size, extracts raw text from
   PDF (`pypdf`), DOCX (`python-docx`), or TXT.
2. **NLP Pipeline** — spaCy NER + regex extract organizations, people, dates,
   and monetary amounts; sentence segmentation feeds the summarizer.
3. **LLM Integration & Prompt Engineering** — `llm_service.py` implements a
   single interface over **Gemini (free tier)**, **OpenAI**, and **local
   Ollama models**, using engineered system + task prompts that request
   **strict JSON** for reliable parsing. If no API key/model is reachable,
   the system automatically falls back to a deterministic rule-based /
   extractive engine — **the app is fully functional with zero API keys**,
   which keeps grading and offline demos frictionless.
4. **AI-Based Risk Detection** — checks for missing standard clauses,
   ambiguous/vague language, unusual payment terms, and legal red flags
   (unlimited liability, broad indemnification, automatic renewal, etc.).
   Every finding has a **severity**, **confidence score**, **evidence
   excerpt**, and a plain-English **explanation** (optionally LLM-enhanced)
   — satisfying the Explainable AI requirement.
5. **Summarization** — executive summary, key obligations, important dates,
   important clauses, and recommended actions (LLM or extractive fallback).
6. **Semantic Search / Vector Search (bonus-capable)** — ChromaDB +
   sentence-transformers embeddings, fully local. Powers natural-language
   queries like *"Show payment terms"* and is the foundation for RAG-based
   Q&A.
7. **Report Generation** — polished PDF and DOCX exports of the full risk
   assessment.

---

## 3. Core Features Implemented (per task spec)

| # | Feature | Status |
|---|---------|--------|
| 1 | Secure Auth (register/login/roles/profile) | ✅ JWT + bcrypt + RBAC |
| 2 | Document Upload (PDF/DOCX/TXT + validation) | ✅ |
| 3 | AI Document Analysis (type, parties, dates, clauses...) | ✅ |
| 4 | Risk Detection (missing clauses, ambiguity, red flags, confidence) | ✅ |
| 5 | AI Summary (executive summary, obligations, dates, actions) | ✅ |
| 6 | Semantic Search (natural language queries) | ✅ |
| 7 | AI Insights Dashboard | ✅ |
| 8 | Report Generation (PDF + DOCX) | ✅ |
| 9 | Document History | ✅ |
| 10 | Admin Panel (users, stats, logs, documents) | ✅ |

### Bonus features implemented
- **Vector Search** (ChromaDB, local embeddings)
- **RAG-style semantic Q&A** over document chunks
- **Docker Deployment** (`docker-compose.yml`)
- **Multi-provider LLM support** (Gemini / OpenAI / Ollama / offline fallback)

### Bonus features not implemented (explicitly out of scope for this submission)
OCR for scanned PDFs, multi-language analysis, voice summaries, email delivery,
version comparison — these are natural next steps and the modular service
layer (`services/`) is structured to make each a self-contained addition.

---

## 4. Quick Start

### Option A — Docker (recommended)
```bash
docker compose up --build
```
- Backend: http://localhost:8000 (Swagger docs at `/docs`)
- Frontend: http://localhost:8501

### Option B — Local scripts
```bash
./run_backend.sh     # terminal 1 — starts FastAPI on :8000
./run_frontend.sh    # terminal 2 — starts Streamlit on :8501
```

### First-time setup
1. Copy `backend/.env.example` to `backend/.env`. **No keys are required** —
   the app runs entirely offline using its rule-based AI engine.
2. To enable LLM-grade extraction/summarization, add a **free Gemini API
   key** (https://aistudio.google.com/app/apikey) to `GEMINI_API_KEY` in
   `.env`, or point `OLLAMA_BASE_URL` at a local Ollama install.
3. Open the frontend, register an account (the **first account becomes
   Admin**), and upload a sample document from `sample_documents/`.

---

## 5. API Overview (see `/docs` for full OpenAPI schema)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account (first user = admin) |
| POST | `/api/auth/login` | Get JWT access token |
| POST | `/api/documents/upload` | Upload PDF/DOCX/TXT |
| GET | `/api/documents` | List my documents |
| POST | `/api/analysis/{id}/run` | Run full AI pipeline on a document |
| GET | `/api/analysis/{id}` | Get analysis + risk findings |
| POST | `/api/search` | Semantic search across documents |
| GET | `/api/dashboard` | AI insights dashboard stats |
| GET | `/api/reports/{id}/pdf` | Download PDF risk report |
| GET | `/api/reports/{id}/docx` | Download DOCX risk report |
| GET | `/api/admin/*` | Admin-only: users, stats, documents, logs |

---

## 6. Technology Stack

- **Backend:** FastAPI, SQLAlchemy, SQLite (swap `DATABASE_URL` for Postgres)
- **Auth:** JWT (`python-jose`) + bcrypt (`passlib`)
- **AI/NLP:** spaCy, Gemini/OpenAI/Ollama (pluggable), regex heuristics
- **Vector Search:** ChromaDB + sentence-transformers
- **Documents:** pypdf, python-docx, reportlab
- **Frontend:** Streamlit with a custom legal-tech theme
- **Deployment:** Docker + docker-compose

## 7. Error Handling & Security Notes
- Global exception handler returns safe, generic error messages (no stack
  traces leaked to clients); details are logged server-side.
- Uploaded files are renamed to random UUIDs on disk and validated for
  extension + size before processing.
- All document/analysis/report endpoints check ownership (`owner_id`) unless
  the caller is an admin.
- Passwords are hashed with bcrypt; JWTs expire after 12 hours by default.

## 8. Known Limitations
- Scanned/image-only PDFs are not OCR'd (flagged as a bonus feature).
- The rule-based fallback is intentionally conservative — real LLM providers
  will generally produce richer, more nuanced summaries and extractions.
- This is an educational/demo-grade project, **not a substitute for legal
  advice** — all outputs should be reviewed by a qualified professional.
