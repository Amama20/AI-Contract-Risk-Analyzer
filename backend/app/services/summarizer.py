"""
Information Extraction + Document Summarization service.

Primary path: LLM with engineered prompts (see llm_service templates) returning
strict JSON. Fallback path: deterministic NLP heuristics (spaCy entities + regex +
extractive sentence scoring) so the feature works even with zero API keys.
"""
import re
from collections import Counter
from typing import Optional

from app.services.llm_service import (
    llm_service, EXTRACTION_SYSTEM_PROMPT, EXTRACTION_PROMPT_TEMPLATE,
    SUMMARY_SYSTEM_PROMPT, SUMMARY_PROMPT_TEMPLATE,
)
from app.services.nlp_pipeline import nlp_pipeline

CONTRACT_TYPE_KEYWORDS = {
    "Non-Disclosure Agreement (NDA)": ["non-disclosure", "confidentiality agreement", "nda"],
    "Employment Agreement": ["employment agreement", "employee", "employer", "job title"],
    "Service Agreement": ["service agreement", "services", "scope of work", "service provider"],
    "Lease Agreement": ["lease", "landlord", "tenant", "premises"],
    "Sales / Purchase Agreement": ["purchase agreement", "sale of goods", "buyer", "seller"],
    "Partnership Agreement": ["partnership agreement", "joint venture"],
    "Licensing Agreement": ["license agreement", "licensor", "licensee"],
    "Loan Agreement": ["loan agreement", "borrower", "lender", "principal amount"],
}

MAX_TEXT_CHARS_FOR_LLM = 12000  # keep prompts within reasonable token budgets


def _truncate(text: str) -> str:
    return text if len(text) <= MAX_TEXT_CHARS_FOR_LLM else text[:MAX_TEXT_CHARS_FOR_LLM]


def _guess_contract_type(text: str) -> Optional[str]:
    lower = text.lower()
    scores = {name: sum(lower.count(kw) for kw in kws) for name, kws in CONTRACT_TYPE_KEYWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General Contract / Agreement"


def _extract_clause_snippet(text: str, keywords: list, window: int = 300) -> Optional[str]:
    for kw in keywords:
        m = re.search(kw, text, re.IGNORECASE)
        if m:
            start = max(0, m.start() - 30)
            end = min(len(text), m.end() + window)
            return text[start:end].strip().replace("\n", " ")
    return None


def fallback_extraction(text: str) -> dict:
    """Deterministic extraction used when no LLM is available."""
    entities = nlp_pipeline.extract_entities(text)
    dates = entities["dates"]
    return {
        "contract_type": _guess_contract_type(text),
        "parties": entities["organizations"][:6] or entities["people"][:6] or [],
        "effective_date": dates[0] if dates else None,
        "expiry_date": dates[1] if len(dates) > 1 else None,
        "payment_terms": _extract_clause_snippet(text, [r"payment terms", r"invoice", r"compensation"]),
        "renewal_clause": _extract_clause_snippet(text, [r"renewal", r"renew"]),
        "confidentiality_clause": _extract_clause_snippet(text, [r"confidential", r"non-disclosure"]),
        "termination_clause": _extract_clause_snippet(text, [r"terminat"]),
        "responsibilities": _extract_clause_snippet(text, [r"responsibilities", r"obligations", r"duties"]),
    }


def fallback_summary(text: str) -> dict:
    """Extractive summary: scores sentences by keyword frequency (TF) and returns the
    top-N as an executive summary; simple but dependency-free."""
    sentences = nlp_pipeline.sentences(text)
    if not sentences:
        return {
            "executive_summary": "The document could not be summarized (insufficient text extracted).",
            "key_obligations": [], "important_dates": [], "important_clauses": [],
            "recommended_actions": ["Review the document manually."],
        }

    words = re.findall(r"[a-zA-Z]{4,}", text.lower())
    freq = Counter(words)
    stop_boost = {"shall", "party", "parties", "agreement", "contract"}
    for w in stop_boost:
        freq[w] = max(freq[w], 1)

    scored = []
    for s in sentences:
        s_words = re.findall(r"[a-zA-Z]{4,}", s.lower())
        score = sum(freq[w] for w in s_words) / (len(s_words) + 1)
        scored.append((score, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    top_sentences = [s for _, s in scored[:5]]

    entities = nlp_pipeline.extract_entities(text)
    obligation_sentences = [s for s in sentences if re.search(r"shall|must|agrees to|responsible for", s, re.I)][:6]
    clause_sentences = [s for s in sentences if re.search(
        r"terminat|confidential|renew|payment|liabilit|indemnif|dispute", s, re.I)][:6]

    return {
        "executive_summary": " ".join(top_sentences),
        "key_obligations": obligation_sentences or ["No explicit obligation statements detected."],
        "important_dates": entities["dates"][:8],
        "important_clauses": clause_sentences or ["No standard clause language detected."],
        "recommended_actions": [
            "Have a qualified attorney review flagged risk items before signing.",
            "Confirm all dates, renewal terms, and payment obligations match business expectations.",
        ],
    }


def extract_fields(text: str) -> tuple[dict, str]:
    """Returns (fields_dict, provider_used)."""
    prompt = EXTRACTION_PROMPT_TEMPLATE.format(text=_truncate(text))
    parsed, provider = llm_service.generate_json(prompt, system=EXTRACTION_SYSTEM_PROMPT)
    if parsed:
        return parsed, provider
    return fallback_extraction(text), "rule_based"


def generate_summary(text: str) -> tuple[dict, str]:
    """Returns (summary_dict, provider_used)."""
    prompt = SUMMARY_PROMPT_TEMPLATE.format(text=_truncate(text))
    parsed, provider = llm_service.generate_json(prompt, system=SUMMARY_SYSTEM_PROMPT)
    if parsed:
        return parsed, provider
    return fallback_summary(text), "rule_based"
