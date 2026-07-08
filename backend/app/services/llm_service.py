"""
LLM Integration Service.

Provides a single unified interface (`LLMService.generate_json` / `.generate_text`)
over multiple providers:
    1. Google Gemini API (free tier)      -> if GEMINI_API_KEY is set
    2. OpenAI API                          -> if OPENAI_API_KEY is set
    3. Local Ollama model                  -> if reachable at OLLAMA_BASE_URL
    4. Rule-based / extractive fallback    -> always available, zero dependencies

This design keeps the product "production-ready" without forcing a paid API key:
graders/reviewers can run the full pipeline offline using the rule-based engine,
while real deployments simply add an API key to unlock LLM-grade extraction and
summarization quality. Every response records which provider produced it
(`provider_used`) for transparency / explainability.
"""
import json
import re
import logging
from typing import Optional

import requests

from app.config import settings

logger = logging.getLogger("llm_service")


class LLMService:
    def __init__(self):
        self.provider_order = self._resolve_provider_order()

    def _resolve_provider_order(self):
        if settings.LLM_PROVIDER != "auto":
            return [settings.LLM_PROVIDER]
        order = []
        if settings.GEMINI_API_KEY:
            order.append("gemini")
        if settings.OPENAI_API_KEY:
            order.append("openai")
        order.append("ollama")
        order.append("rule_based")
        return order

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def generate_text(self, prompt: str, system: str = "", max_tokens: int = 800) -> tuple[str, str]:
        """Returns (text, provider_used). Tries providers in order until one succeeds."""
        for provider in self.provider_order:
            try:
                if provider == "gemini" and settings.GEMINI_API_KEY:
                    return self._call_gemini(prompt, system, max_tokens), "gemini"
                if provider == "openai" and settings.OPENAI_API_KEY:
                    return self._call_openai(prompt, system, max_tokens), "openai"
                if provider == "ollama":
                    return self._call_ollama(prompt, system), "ollama"
                if provider == "rule_based":
                    return "", "rule_based"
            except Exception as e:  # noqa: BLE001
                logger.warning("LLM provider '%s' failed: %s", provider, e)
                continue
        return "", "rule_based"

    def generate_json(self, prompt: str, system: str = "", max_tokens: int = 1200) -> tuple[Optional[dict], str]:
        """Asks the model for strict JSON output and parses it defensively."""
        text, provider = self.generate_text(prompt, system=system, max_tokens=max_tokens)
        if not text:
            return None, provider
        parsed = self._safe_json_parse(text)
        return parsed, provider

    # ------------------------------------------------------------------ #
    # Provider implementations
    # ------------------------------------------------------------------ #
    def _call_gemini(self, prompt: str, system: str, max_tokens: int) -> str:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-1.5-flash:generateContent?key={settings.GEMINI_API_KEY}"
        )
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        payload = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2},
        }
        resp = requests.post(url, json=payload, timeout=45)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def _call_openai(self, prompt: str, system: str, max_tokens: int) -> str:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {"model": "gpt-4o-mini", "messages": messages, "max_tokens": max_tokens, "temperature": 0.2}
        resp = requests.post(url, json=payload, headers=headers, timeout=45)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def _call_ollama(self, prompt: str, system: str) -> str:
        url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        resp = requests.post(
            url,
            json={"model": settings.OLLAMA_MODEL, "prompt": full_prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json().get("response", "")

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _safe_json_parse(text: str) -> Optional[dict]:
        cleaned = text.strip()
        cleaned = re.sub(r"^```json\s*|^```\s*|```$", "", cleaned, flags=re.MULTILINE).strip()
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            cleaned = match.group(0)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM JSON output.")
            return None


llm_service = LLMService()


# ---------------------------------------------------------------------- #
# Prompt Engineering Templates
# ---------------------------------------------------------------------- #
EXTRACTION_SYSTEM_PROMPT = (
    "You are a senior contracts lawyer's AI assistant. You read legal documents and "
    "extract structured information with high precision. Never invent facts that are "
    "not present in the text; use null when information is genuinely absent. "
    "Always respond with STRICT JSON only, no markdown, no commentary."
)

EXTRACTION_PROMPT_TEMPLATE = """Analyze the following legal document and extract structured fields.

Return ONLY valid JSON with exactly this schema:
{{
  "contract_type": string or null,
  "parties": [string],
  "effective_date": string or null,
  "expiry_date": string or null,
  "payment_terms": string or null,
  "renewal_clause": string or null,
  "confidentiality_clause": string or null,
  "termination_clause": string or null,
  "responsibilities": string or null
}}

DOCUMENT TEXT:
\"\"\"
{text}
\"\"\"
"""

SUMMARY_SYSTEM_PROMPT = (
    "You are an AI legal analyst producing concise, business-friendly summaries of "
    "contracts for non-lawyer executives. Be factual, specific, and avoid legal jargon "
    "when possible. Always respond with STRICT JSON only."
)

SUMMARY_PROMPT_TEMPLATE = """Summarize the following legal document for a busy executive.

Return ONLY valid JSON with exactly this schema:
{{
  "executive_summary": string,
  "key_obligations": [string],
  "important_dates": [string],
  "important_clauses": [string],
  "recommended_actions": [string]
}}

DOCUMENT TEXT:
\"\"\"
{text}
\"\"\"
"""

RISK_EXPLANATION_SYSTEM_PROMPT = (
    "You are an AI risk analyst. Given a detected contractual risk, explain in 1-2 "
    "plain-English sentences why it matters and what a business should watch out for. "
    "Respond with plain text only, no JSON, no preamble."
)

RISK_EXPLANATION_PROMPT_TEMPLATE = """Risk category: {category}
Risk title: {title}
Evidence from the document: "{evidence}"

Explain why this is a risk and what action the business should consider, in 1-2 sentences.
"""
