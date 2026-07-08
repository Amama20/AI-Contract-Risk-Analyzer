# AI Processing Workflow

This document describes the end-to-end pipeline executed each time a document is
analyzed (`POST /api/analysis/{document_id}/run`).

```
 ┌──────────────┐   ┌────────────────────┐   ┌───────────────────────┐
 │  1. Upload   │──▶│ 2. Validate & Save │──▶│ 3. Text Extraction     │
 │  (PDF/DOCX/  │   │  (type, size,      │   │  (pypdf / python-docx  │
 │   TXT)       │   │   secure filename) │   │   / plain read)        │
 └──────────────┘   └────────────────────┘   └───────────┬───────────┘
                                                          ▼
                                       ┌──────────────────────────────────┐
                                       │ 4. NLP Pipeline (spaCy + regex)  │
                                       │    entities: orgs, people,       │
                                       │    dates, money · sentence split │
                                       └───────────────┬──────────────────┘
                                                        ▼
                     ┌───────────────────────────────────────────────────────┐
                     │ 5. LLM Integration (Prompt-Engineered, JSON-strict)   │
                     │    Provider order: Gemini → OpenAI → Ollama →        │
                     │    Rule-based fallback (always available)            │
                     ├───────────────────────┬───────────────────────────────┤
                     │ 5a. Field Extraction   │ 5b. Summarization            │
                     │   contract_type,       │   executive_summary,         │
                     │   parties, dates,       │   key_obligations,           │
                     │   payment/renewal/      │   important_dates/clauses,   │
                     │   confidentiality/      │   recommended_actions        │
                     │   termination clauses   │                              │
                     └───────────────────────┴───────────────────────────────┘
                                                        ▼
                                   ┌────────────────────────────────────┐
                                   │ 6. Risk Detection (rule-based +    │
                                   │    optional LLM explanations)      │
                                   │    - Missing clause checks         │
                                   │    - Ambiguous language detection  │
                                   │    - Unusual payment term rules    │
                                   │    - Legal red-flag patterns       │
                                   │    → severity + confidence + %     │
                                   │      evidence + explanation each   │
                                   └───────────────────┬────────────────┘
                                                        ▼
                                   ┌────────────────────────────────────┐
                                   │ 7. Overall Risk Score (0-100)      │
                                   │    weighted by severity ×          │
                                   │    confidence across findings      │
                                   └───────────────────┬────────────────┘
                                                        ▼
                     ┌───────────────────────────────────────────────────────┐
                     │ 8. Vector Indexing (ChromaDB + sentence-transformers) │
                     │    chunks the document for semantic search / RAG     │
                     └───────────────────────────────┬───────────────────────┘
                                                        ▼
                                   ┌────────────────────────────────────┐
                                   │ 9. Persist to DB                   │
                                   │    Analysis + RiskFinding rows     │
                                   └───────────────────┬────────────────┘
                                                        ▼
                     ┌───────────────────────────────────────────────────────┐
                     │ 10. Presentation Layer                                │
                     │     - Streamlit analysis view (tabs, badges, scores) │
                     │     - AI Insights Dashboard aggregation              │
                     │     - PDF / DOCX report export                       │
                     │     - Semantic search over indexed chunks             │
                     └───────────────────────────────────────────────────────┘
```

## Prompt Engineering Notes
- Both LLM calls (`extract_fields`, `generate_summary`) use a **system prompt**
  that fixes the model's persona/constraints (never invent facts, JSON-only
  output) and a **task prompt template** that embeds the document text and a
  strict output schema — reducing parsing failures and hallucination.
- `_safe_json_parse` defensively strips markdown code fences and extracts the
  first `{...}` block before parsing, so minor formatting drift from the LLM
  doesn't break the pipeline.
- If JSON parsing fails or no provider is reachable, the system transparently
  falls back to the deterministic engine — the `llm_provider_used` field on
  the Analysis record always records which path was actually taken, for
  explainability/auditing.

## Explainability
Every risk finding stores: `category`, `title`, `description` (rule-based
rationale), `confidence` (0-1), `evidence_text` (the exact excerpt that
triggered the rule), and `explanation` (plain-English rationale, optionally
LLM-generated). This satisfies the "Explainable AI Outputs" objective — a
reviewer can always trace a flagged risk back to the exact text that caused it.
