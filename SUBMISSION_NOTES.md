# Submission Notes — AI-3 Contract Risk Analyzer

This build has been checked against the AI-3 task requirements and updated for a complete end-to-end demo.

## Updated in this version

- Completed the Streamlit frontend pages after login:
  - Dashboard
  - Upload & Analyze
  - Document History
  - Full Analysis View
  - Semantic Search
  - Profile Management
  - Admin Panel
- Fixed the frontend upload API so Streamlit file uploads are sent correctly to FastAPI.
- Added professional analysis tabs for summary, clause extraction, risk findings, and report downloads.
- Added PDF/DOCX report content for clause analysis and recommendations.
- Added semantic-search fallback so search still works even if ChromaDB/sentence-transformers are not available locally.
- Added clearer error handling in the frontend API client.
- Added `pandas` to frontend requirements for table rendering.

## How to run locally

Terminal 1:

```bash
cd backend
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Terminal 2:

```bash
cd frontend
python -m venv venv
venv\Scripts\activate   # Windows
pip install -r requirements.txt
streamlit run app.py
```

Open:

- Backend docs: http://127.0.0.1:8000/docs
- Frontend: http://localhost:8501

If your backend is running on port `8001`, start Streamlit like this:

```bash
set API_BASE_URL=http://127.0.0.1:8001
streamlit run app.py
```

## Demo flow

1. Register the first user. It becomes Admin automatically.
2. Upload one file from `sample_documents/`.
3. Click **Upload & Run AI Analysis**.
4. Open **Analysis** to view extracted fields, risks, confidence scores, explanations, and recommendations.
5. Open **Semantic Search** and ask: `Show payment terms` or `What are the termination conditions?`.
6. Generate PDF/DOCX reports from the **Reports** tab.
