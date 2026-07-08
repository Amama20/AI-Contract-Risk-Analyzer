# ⚖️ AI-Powered Contract & Legal Document Risk Analyzer

**Teyzix Core Internship — Task ID: AI-3**

# AI-Powered Contract & Legal Document Risk Analyzer

An AI-powered legal document analysis platform that helps users upload contracts, extract important clauses, detect legal risks, generate summaries, perform semantic search, and export professional risk assessment reports.

The system combines NLP techniques, LLM integration, rule-based AI fallback, and vector search to provide explainable contract intelligence.

---

# 1. Architecture Overview

```
contract-risk-analyzer/

├── backend/                         FastAPI application (REST API + AI pipeline)
│   ├── app/
│   │   ├── main.py                  Application entrypoint, CORS, error handling
│   │   ├── config.py                Environment-based configuration
│   │   ├── database.py              SQLAlchemy database setup
│   │   ├── models.py                Database ORM models
│   │   ├── schemas.py               Pydantic request/response schemas
│   │   ├── security.py              JWT authentication + role handling
│   │   │
│   │   ├── routers/
│   │   │   ├── auth.py              Registration, login, profile
│   │   │   ├── documents.py         Upload, list, delete documents
│   │   │   ├── analysis.py          AI analysis pipeline orchestration
│   │   │   ├── search.py            Semantic search API
│   │   │   ├── dashboard.py         Dashboard statistics
│   │   │   ├── reports.py           PDF/DOCX report generation
│   │   │   └── admin.py             User management and logs
│   │   │
│   │   └── services/
│   │       ├── document_processor.py  PDF/DOCX/TXT extraction
│   │       ├── nlp_pipeline.py        NLP entity extraction
│   │       ├── llm_service.py         LLM provider integration
│   │       ├── summarizer.py          Contract summarization
│   │       ├── risk_detector.py       Risk detection engine
│   │       ├── vector_store.py        ChromaDB semantic search
│   │       └── report_generator.py    PDF/DOCX report creation
│   │
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/                        Streamlit frontend application
│   ├── app.py                       Authentication, dashboard, analysis UI
│   ├── style.css                    Custom legal-tech theme
│   └── utils/
│       └── api_client.py            Backend API communication
│
├── sample_documents/                Sample legal contracts for testing
│   ├── employment_contract.txt
│   ├── sample_lease_agreement.txt
│   ├── sample_nda.txt
│   ├── sample_service_agreement.txt
│   └── vendor_agreement.txt
│
├── docker-compose.yml               Container deployment configuration
├── Dockerfile.backend
├── Dockerfile.frontend
├── run_backend.sh
├── run_frontend.sh
└── README.md
```

### Design Principle

The project follows a modular architecture.

Routers only handle HTTP requests, validation, and responses. Business logic is separated into service modules, making the system easier to maintain, test, and extend.

---

# 2. AI / NLP Pipeline

## Document Processing

- Validates uploaded files
- Supports:
  - PDF
  - DOCX
  - TXT
- Extracts document text using appropriate parsers.

## NLP Pipeline

Uses NLP techniques for extracting:

- Organizations
- People
- Dates
- Monetary values
- Important sentences

Sentence segmentation is used for summarization and clause analysis.

## LLM Integration & Prompt Engineering

The system supports configurable LLM providers including:

- Gemini
- OpenAI
- Ollama

The application uses structured prompts and JSON-based responses for reliable extraction.

If no external AI provider is available, the system automatically switches to a deterministic rule-based fallback engine, allowing offline demonstrations without API keys.

## AI Risk Detection

The risk engine identifies:

- Missing legal clauses
- Ambiguous contract language
- Payment risks
- Renewal risks
- Liability concerns
- Confidentiality issues
- Other legal red flags

Each finding includes:

- Risk category
- Severity level
- Confidence score
- Evidence text
- Explanation

This provides explainable AI-based analysis.

## Contract Summarization

Generates:

- Executive summary
- Key obligations
- Important dates
- Important clauses
- Recommended actions

## Semantic Search

Uses:

- ChromaDB vector database
- Sentence-transformer embeddings

Users can search contracts using natural language queries.

Example:

```
Show payment terms
```

or

```
What are the termination conditions?
```

## Report Generation

Generates professional:

- PDF reports
- DOCX reports

containing contract insights and risk assessment.

---

# 3. Core Features Implemented

| Feature | Status |
|---|---|
| User Authentication | ✅ JWT + bcrypt |
| Role Based Access Control | ✅ Admin/User roles |
| Document Upload | ✅ PDF/DOCX/TXT support |
| Contract Analysis | ✅ |
| Clause Extraction | ✅ |
| AI Summary Generation | ✅ |
| Risk Detection | ✅ |
| Explainable Risk Findings | ✅ |
| Semantic Search | ✅ |
| Dashboard Analytics | ✅ |
| Document History | ✅ |
| PDF Report Export | ✅ |
| DOCX Report Export | ✅ |
| Admin Panel | ✅ |

---

# 4. Additional Features

Implemented:

- Vector search using ChromaDB
- RAG-style document querying foundation
- Multi-provider LLM support
- Offline fallback AI engine
- Docker configuration
- Modular service architecture

Future improvements:

- OCR for scanned PDFs
- Multi-language contract analysis
- Voice summaries
- Email report delivery
- Contract version comparison

---

# 5. Quick Start

## Option 1: Local Setup

### Backend

Navigate to backend:

```bash
cd backend
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create environment file:

```bash
copy .env.example .env
```

Run FastAPI:

```bash
uvicorn app.main:app --reload --port 8000
```

Backend:

```
http://localhost:8000
```

Swagger documentation:

```
http://localhost:8000/docs
```

---

### Frontend

Navigate to frontend:

```bash
cd frontend
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run Streamlit:

```bash
streamlit run app.py
```

Frontend:

```
http://localhost:8501
```

---

# 6. Docker Setup

Docker configuration files are included for containerized deployment.

Run:

```bash
docker compose up --build
```

Services:

Backend:

```
http://localhost:8000
```

Frontend:

```
http://localhost:8501
```

---

# 7. API Overview

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login and receive JWT |
| GET | `/api/documents` | List documents |
| POST | `/api/documents/upload` | Upload contract |
| POST | `/api/analysis/{id}/run` | Run AI analysis |
| GET | `/api/analysis/{id}` | Get analysis result |
| POST | `/api/search` | Semantic document search |
| GET | `/api/dashboard` | Dashboard statistics |
| GET | `/api/reports/{id}/pdf` | Download PDF report |
| GET | `/api/reports/{id}/docx` | Download DOCX report |
| GET | `/api/admin/*` | Admin operations |

---

# 8. Technology Stack

## Backend

- FastAPI
- SQLAlchemy
- SQLite
- Pydantic

## Authentication

- JWT
- bcrypt hashing
- Role-based access control

## AI / NLP

- spaCy
- Gemini/OpenAI/Ollama integration
- Rule-based NLP processing
- Prompt engineering

## Vector Search

- ChromaDB
- Sentence Transformers

## Documents

- pypdf
- python-docx
- reportlab

## Frontend

- Streamlit
- Custom CSS styling

## Deployment

- Docker
- Docker Compose

---

# 9. Security & Error Handling

Implemented security measures:

- Password hashing using bcrypt
- JWT authentication
- Protected API endpoints
- User document ownership checks
- File type validation
- File size validation
- Safe error responses
- Server-side logging

Uploaded files are renamed using unique identifiers to prevent filename conflicts.

---

# 10. Known Limitations

- Scanned image-only PDFs require OCR support.
- Rule-based fallback provides reliable offline analysis but may be less detailed than external LLM providers.
- AI-generated results should be reviewed by qualified legal professionals.

This project is intended as an AI legal document analysis assistant and not as a replacement for professional legal advice.