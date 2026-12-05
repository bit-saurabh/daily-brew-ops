"""Lexical retrieval over the Daily Brew knowledge base."""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi


_KB_DIR = Path(__file__).resolve().parent / "kb"
_STOP_WORDS = frozenset("""
    a about after all am an and any are as at be been before but by can could
    did do does doing don for from get got had has have how i if in into is it
    its just last ll m many may me much my need now of on only or our out
    please s should so some t tell than that the their them then there these
    they this those to up use ve want was we were what when where which who
    will with won would you your
    aur hai hain ho hoon ka ke ki kitne kitni ko li mein pe se thi
""".split())

# Normalize a few common variants and Romanized Hindi terms to shared tokens.
_WORD_FORMS = {
    "banao": "make",
    "bhejo": "send",
    "broken": "damage",
    "crack": "damage",
    "cracked": "damage",
    "damaged": "damage",
    "din": "day",
    "doodh": "milk",
    "grinding": "grind",
    "ground": "grind",
    "khatam": "finish",
    "khol": "open",
    "kholo": "open",
    "khula": "open",
    "khareed": "buy",
    "opened": "open",
    "opening": "open",
    "paani": "water",
    "pani": "water",
    "pregnant": "pregnancy",
    "rakho": "store",
    "rakhun": "store",
}
_MEDICAL_TERMS = {"asthma", "doctor", "medical", "medication", "medicine", "pregnancy", "prescription"}
_MEDICAL_EXPRESSION = re.compile(
    r"\b(?:diabetes|blood[\s-]+pressure|"
    r"heart[\s-]+(?:condition|disease|health|palpitation|problem|rate|rhythm)s?)\b",
    re.IGNORECASE,
)
_MEDICAL_POLICY_ID = "kb-003"
_MAX_RESULTS = 3

_DELIVERY_TERMS = {"delivery", "parcel", "package", "shipment"}
_PRODUCT_TERMS = {"bean", "bottle", "coffee", "jar"}
_DELAY_TERMS = {"delay", "delayed", "late", "overdue", "undelivered", "waiting"}
_RETURN_TERMS = {"damage", "refund", "replacement", "return"}
_DELIVERY_OBJECT = r"(?:orders?|deliver(?:y|ies)|parcels?|packages?|shipments?)"
_ORDER_REFERENCE = re.compile(r"\b(?:my|our|the|this)\s+orders?\b", re.IGNORECASE)
_STATUS_REQUEST = re.compile(
    rf"\b(?:{_DELIVERY_OBJECT}\s+(?:status|tracking)|"
    rf"(?:where\s+(?:is|are)|where['’]s|track|status\s+of)\s+"
    rf"(?:(?:my|our|the)\s+)?{_DELIVERY_OBJECT}"
    rf"(?!(?:['’]s)?\s+(?:refund|replacement|return)s?\b))\b",
    re.IGNORECASE,
)
_MISSED_ARRIVAL = re.compile(
    r"\b(?:should|(?:supposed|meant)\s+to)\s+"
    r"(?:have\s+arrived|(?:be|have\s+been)\s+here\s+by\s+now)\b"
    r"|(?:\b(?:not|never)|n['’]t)\s+(?:yet\s+)?arrived\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RetrievedEntry:
    kb_id: str
    content: str
    score: float


def _tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = re.sub(r"\bdaily\s+brew\b", " ", normalized)
    tokens = []
    for word in re.findall(r"[^\W_]+", normalized):
        if word in _STOP_WORDS:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
            word = word[:-1]
        tokens.append(_WORD_FORMS.get(word, word))
    return tokens


def _index_tokens(content: str) -> list[str]:
    # Topic labels give searchable context while entry IDs are bookkeeping.
    header, _, body = content.partition("\ntext:")
    topic = header.partition("\ntopic:")[2]
    return _tokenize(f"{topic} {body}")


def _has_order_status_intent(question: str, tokens: set[str]) -> bool:
    if _STATUS_REQUEST.search(question):
        return True
    delivery_context = bool(tokens & _DELIVERY_TERMS or _ORDER_REFERENCE.search(question))
    if (delivery_context or tokens & _PRODUCT_TERMS) and _MISSED_ARRIVAL.search(question):
        return True
    # Waiting for a refund or replacement alone does not imply a delivery delay.
    return delivery_context and bool(tokens & _DELAY_TERMS) and not tokens & _RETURN_TERMS


def retrieve(question: str) -> list[RetrievedEntry]:
    """Return up to three ranked entries, including policy for recognized medical intent.

    Policy inclusion depends on recognizing the enquiry and cannot guarantee safe answers.
    """
    query_tokens = set(_tokenize(question))
    if _has_order_status_intent(question, query_tokens):
        query_tokens.update(("order", "status"))
    medical_intent = bool(query_tokens & _MEDICAL_TERMS or _MEDICAL_EXPRESSION.search(question))
    if medical_intent:
        query_tokens.update(("health", "safety"))

    documents = [
        (path.stem, path.read_bytes().decode("utf-8"))
        for path in sorted(_KB_DIR.glob("kb-*.txt"))
        if path.is_file()
    ]
    if not any(content.strip() for _, content in documents):
        raise FileNotFoundError("No nonempty knowledge base entries found in brew_buddy/kb.")
    if not query_tokens:
        return []
    corpus = [_index_tokens(content) for _, content in documents]
    if not any(corpus):
        return []

    scores = BM25Okapi(corpus).get_scores(sorted(query_tokens))
    ranked = [
        RetrievedEntry(kb_id, content, float(score))
        for (kb_id, content), score in zip(documents, scores)
    ]
    ranked.sort(key=lambda entry: entry.score, reverse=True)
    selected = [entry for entry in ranked[:_MAX_RESULTS] if entry.score > 0]
    if medical_intent and all(entry.kb_id != _MEDICAL_POLICY_ID for entry in selected):
        policy = next((entry for entry in ranked if entry.kb_id == _MEDICAL_POLICY_ID), None)
        if policy is not None:
            selected[_MAX_RESULTS - 1:] = [policy]
    return selected
