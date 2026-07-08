"""
NLP Pipeline service.
Uses spaCy for entity recognition (dates, organizations, money) and sentence
segmentation, providing a deterministic fallback layer that complements the LLM.
"""
import re
from functools import lru_cache

DATE_REGEX = re.compile(
    r"\b((?:\d{1,2}(?:st|nd|rd|th)?\s+)?(?:January|February|March|April|May|June|July|"
    r"August|September|October|November|December)\.?\s+\d{1,2},?\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
    re.IGNORECASE,
)

MONEY_REGEX = re.compile(
    r"(?:USD|US\$|\$|Rs\.?|PKR|EUR|€|£|GBP)\s?[\d,]+(?:\.\d{2})?|\b\d[\d,]*\s?(?:dollars|USD)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _load_spacy():
    """Lazily load spaCy model. Falls back to a blank pipeline if the model isn't installed."""
    import spacy
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        # Model not downloaded (e.g. offline environment) -> blank English pipeline
        # with sentence boundaries so the rest of the pipeline keeps working.
        nlp = spacy.blank("en")
        nlp.add_pipe("sentencizer")
        return nlp


class NLPPipeline:
    """Deterministic NLP layer used both as a standalone signal and as a fallback
    when no LLM API key is configured."""

    def __init__(self):
        self.nlp = _load_spacy()

    def process(self, text: str):
        # spaCy has a default max_length; truncate very large documents defensively.
        capped = text[: self.nlp.max_length - 1000] if len(text) > self.nlp.max_length else text
        return self.nlp(capped)

    def sentences(self, text: str):
        doc = self.process(text)
        return [s.text.strip() for s in doc.sents if s.text.strip()]

    def extract_entities(self, text: str) -> dict:
        doc = self.process(text)
        orgs, people, dates_spacy = set(), set(), set()
        for ent in doc.ents:
            if ent.label_ == "ORG":
                orgs.add(ent.text.strip())
            elif ent.label_ == "PERSON":
                people.add(ent.text.strip())
            elif ent.label_ == "DATE":
                dates_spacy.add(ent.text.strip())

        regex_dates = set(m.group(0) for m in DATE_REGEX.finditer(text))
        money_mentions = list(dict.fromkeys(m.group(0) for m in MONEY_REGEX.finditer(text)))

        return {
            "organizations": sorted(orgs)[:15],
            "people": sorted(people)[:15],
            "dates": sorted(dates_spacy | regex_dates, key=len)[:20],
            "money_mentions": money_mentions[:20],
        }

    def word_count(self, text: str) -> int:
        return len(text.split())


nlp_pipeline = NLPPipeline()
