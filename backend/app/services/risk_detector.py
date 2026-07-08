"""
AI-Based Risk Detection Service.

Combines deterministic rule-based heuristics (keyword/regex pattern matching over
required clause categories, ambiguous language, and unusual payment terms) with an
optional LLM pass that adds plain-English explanations. Every finding carries a
confidence score and explanation so results remain explainable (Explainable AI).
"""
import re
from dataclasses import dataclass, field
from typing import List

from app.services.llm_service import (
    llm_service, RISK_EXPLANATION_SYSTEM_PROMPT, RISK_EXPLANATION_PROMPT_TEMPLATE,
)

# Clauses every well-formed contract is expected to address.
REQUIRED_CLAUSES = {
    "Termination Clause": [r"terminat", r"end of (this )?agreement"],
    "Confidentiality Clause": [r"confidential", r"non-disclosure", r"nda\b"],
    "Payment Terms": [r"payment", r"invoice", r"fee[s]?\b", r"compensation"],
    "Renewal Clause": [r"renew", r"extension of (this )?agreement"],
    "Governing Law": [r"governing law", r"jurisdiction", r"applicable law"],
    "Liability / Indemnification": [r"liabilit", r"indemnif"],
    "Dispute Resolution": [r"dispute", r"arbitration", r"mediation"],
}

AMBIGUOUS_PHRASES = [
    "reasonable efforts", "as needed", "at their discretion", "if applicable",
    "from time to time", "commercially reasonable", "best efforts", "as soon as possible",
    "subject to change", "may be amended", "in good faith", "to the extent possible",
    "as mutually agreed", "without limitation",
]

UNUSUAL_PAYMENT_PATTERNS = [
    (r"immediately upon (demand|request)", "Payment due immediately upon demand gives no grace period."),
    (r"non[\s-]?refundable", "Non-refundable payment terms increase financial risk if the deal falls through."),
    (r"penalt(y|ies)\s+of\s+\d+%", "Steep penalty clauses can create outsized financial exposure."),
    (r"late fee[s]?\s+of\s+\d+%", "High late fees can compound quickly and should be reviewed."),
    (r"full payment.{0,20}(advance|upfront)", "100% upfront payment is unusual and risky for the paying party."),
]


@dataclass
class Finding:
    category: str
    title: str
    description: str
    severity: str          # low | medium | high | critical
    confidence: float      # 0-1
    evidence_text: str = ""
    explanation: str = ""


def _find_evidence(text: str, patterns: List[str], window: int = 120) -> str:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            start = max(0, m.start() - window // 2)
            end = min(len(text), m.end() + window // 2)
            return text[start:end].strip().replace("\n", " ")
    return ""


def detect_missing_clauses(text: str) -> List[Finding]:
    findings = []
    for clause_name, patterns in REQUIRED_CLAUSES.items():
        found = any(re.search(p, text, re.IGNORECASE) for p in patterns)
        if not found:
            findings.append(Finding(
                category="Missing Clause",
                title=f"Missing: {clause_name}",
                description=f"The document does not appear to contain a {clause_name.lower()}.",
                severity="high" if clause_name in ("Termination Clause", "Confidentiality Clause") else "medium",
                confidence=0.75,
                evidence_text="",
            ))
    return findings


def detect_ambiguous_statements(text: str) -> List[Finding]:
    findings = []
    lower = text.lower()
    for phrase in AMBIGUOUS_PHRASES:
        count = lower.count(phrase)
        if count > 0:
            evidence = _find_evidence(text, [re.escape(phrase)])
            findings.append(Finding(
                category="Ambiguous Statement",
                title=f'Vague language: "{phrase}"',
                description=(
                    f'The phrase "{phrase}" appears {count} time(s) and can be interpreted '
                    "in multiple ways, creating room for disputes."
                ),
                severity="low" if count == 1 else "medium",
                confidence=min(0.5 + 0.1 * count, 0.9),
                evidence_text=evidence,
            ))
    return findings


def detect_unusual_payment_terms(text: str) -> List[Finding]:
    findings = []
    for pattern, explanation in UNUSUAL_PAYMENT_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            evidence = _find_evidence(text, [pattern])
            findings.append(Finding(
                category="Unusual Payment Term",
                title="Unusual payment condition detected",
                description=explanation,
                severity="high",
                confidence=0.7,
                evidence_text=evidence,
            ))

    if not re.search(r"payment|invoice|fee|compensation", text, re.IGNORECASE):
        findings.append(Finding(
            category="Unusual Payment Term",
            title="No payment terms specified",
            description="No payment, invoicing, or compensation terms could be located in the document.",
            severity="high",
            confidence=0.6,
        ))
    return findings


def detect_legal_red_flags(text: str) -> List[Finding]:
    red_flags = [
        (r"unlimited liability", "Unlimited liability exposes a party to unbounded financial risk.", "critical"),
        (r"waive[s]?\s+(all|any)\s+right", "Broad waiver of rights can strip away important legal protections.", "high"),
        (r"sole discretion", "Granting one party sole discretion can create a power imbalance.", "medium"),
        (r"perpetual", "Perpetual terms/obligations may bind a party indefinitely without an exit.", "high"),
        (r"automatic(ally)?\s+renew", "Automatic renewal clauses can lock parties in if notice deadlines are missed.", "medium"),
        (r"non[\s-]?compete", "Non-compete clauses can restrict future business or employment opportunities.", "medium"),
        (r"liquidated damages", "Liquidated damages clauses pre-set penalty amounts that may be disproportionate.", "medium"),
        (r"indemnif(y|ication).{0,40}(any and all|all claims)", "Broad indemnification language can create open-ended liability.", "high"),
    ]
    findings = []
    for pattern, desc, severity in red_flags:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            evidence = _find_evidence(text, [pattern])
            findings.append(Finding(
                category="Legal Red Flag",
                title=f"Red flag: {m.group(0)}",
                description=desc,
                severity=severity,
                confidence=0.65,
                evidence_text=evidence,
            ))
    return findings


def enrich_with_llm_explanations(findings: List[Finding]) -> str:
    """Attempts to add an LLM-generated plain-English explanation to each finding.
    Falls back to the rule-based description if no LLM provider is available."""
    provider_used = "rule_based"
    for f in findings:
        if not f.evidence_text and f.category != "Missing Clause":
            f.explanation = f.description
            continue
        prompt = RISK_EXPLANATION_PROMPT_TEMPLATE.format(
            category=f.category, title=f.title, evidence=f.evidence_text or "N/A"
        )
        text, provider = llm_service.generate_text(prompt, system=RISK_EXPLANATION_SYSTEM_PROMPT, max_tokens=150)
        if text.strip():
            f.explanation = text.strip()
            provider_used = provider
        else:
            f.explanation = f.description
    return provider_used


def compute_overall_risk_score(findings: List[Finding]) -> float:
    """Weighted 0-100 risk score. More/severe findings -> higher score."""
    if not findings:
        return 5.0
    weights = {"low": 5, "medium": 12, "high": 20, "critical": 30}
    raw = sum(weights.get(f.severity, 10) * f.confidence for f in findings)
    return round(min(raw, 100.0), 1)


def run_risk_detection(text: str) -> tuple[List[Finding], float, str]:
    findings: List[Finding] = []
    findings += detect_missing_clauses(text)
    findings += detect_ambiguous_statements(text)
    findings += detect_unusual_payment_terms(text)
    findings += detect_legal_red_flags(text)

    provider_used = enrich_with_llm_explanations(findings)
    score = compute_overall_risk_score(findings)
    return findings, score, provider_used
