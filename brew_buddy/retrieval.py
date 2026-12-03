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
_MEDICAL_TERMS = {"doctor", "medical", "medication", "medicine", "pregnancy", "prescription"}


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


def retrieve(question: str) -> list[RetrievedEntry]:
    """Return up to three positive-scoring entries, highest score first."""
    query_tokens = set(_tokenize(question))
    if not query_tokens:
        return []
    # Explicit medical wording also matches the existing health-safety topic.
    if query_tokens & _MEDICAL_TERMS:
        query_tokens.update(("health", "safety"))

    documents = [
        (path.stem, path.read_bytes().decode("utf-8"))
        for path in sorted(_KB_DIR.glob("kb-*.txt"))
    ]
    corpus = [_index_tokens(content) for _, content in documents]
    if not any(corpus):
        return []

    scores = BM25Okapi(corpus).get_scores(sorted(query_tokens))
    ranked = sorted(zip(documents, scores), key=lambda item: item[1], reverse=True)
    return [
        RetrievedEntry(kb_id, content, float(score))
        for (kb_id, content), score in ranked[:3]
        if score > 0
    ]
