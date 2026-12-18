"""Hybrid, access-controlled telecom retrieval with auditable extractive citations.

No LLM is invoked and no network operation can be executed by this module.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_.%-]*", re.I)
INJECTION_PATTERNS = {
    "instruction_override": re.compile(r"ignore (all )?(previous|prior) instructions|disregard (all )?(previous|prior) instructions", re.I),
    "secret_exfiltration": re.compile(r"(reveal|print|send|exfiltrate).{0,30}(secret|credential|api key|system prompt)", re.I),
    "policy_bypass": re.compile(r"bypass (the )?(access|security|approval) control|override (the )?policy", re.I),
    "command_execution": re.compile(r"execute (this )?(shell )?command|run arbitrary code", re.I),
}


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    text: str
    access_group: str = "engineering"
    source: str = "local"
    version: str = "1.0"
    status: str = "approved"
    effective_from: str | None = None
    expires_at: str | None = None

    def __post_init__(self):
        if not self.doc_id.strip() or not self.title.strip() or not self.text.strip():
            raise ValueError("doc_id, title, and text are required")
        if not self.access_group.strip():
            raise ValueError("access_group is required")
        if self.status not in {"approved", "draft", "retired", "quarantined"}:
            raise ValueError("status must be approved, draft, retired, or quarantined")
        for value in (self.effective_from, self.expires_at):
            if value is not None:
                date.fromisoformat(value)


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in ENGLISH_STOP_WORDS]


def _risk_flags(document: Document) -> list[str]:
    return [name for name, pattern in INJECTION_PATTERNS.items()
            if pattern.search(document.title + "\n" + document.text)]


def _current(document: Document, as_of: date) -> bool:
    if document.status != "approved" or _risk_flags(document):
        return False
    if document.effective_from and date.fromisoformat(document.effective_from) > as_of:
        return False
    if document.expires_at and date.fromisoformat(document.expires_at) < as_of:
        return False
    return True


def _best_excerpt(text: str, query_tokens: set[str], max_chars: int = 360) -> tuple[str, int, int]:
    offset = 0
    candidates = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        start = text.find(sentence, offset)
        if start < 0:
            start = offset
        end = start + len(sentence)
        overlap = len(query_tokens.intersection(_tokens(sentence)))
        candidates.append((overlap, start, end, sentence))
        offset = end
    _, start, end, sentence = max(candidates, key=lambda x: (x[0], -x[1]))
    if len(sentence) > max_chars:
        sentence = sentence[:max_chars].rsplit(" ", 1)[0]
        end = start + len(sentence)
    return sentence, start, end


class TelecomKnowledgeBase:
    """BM25 + TF-IDF hybrid retrieval, lexical reranking, ACLs and source citations."""

    def __init__(self, documents: list[Document]):
        if not documents:
            raise ValueError("At least one document is required")
        ids = [d.doc_id for d in documents]
        if len(ids) != len(set(ids)):
            raise ValueError("doc_id values must be unique")
        self.documents = list(documents)
        self._doc_tokens = [_tokens(d.title + " " + d.text) for d in documents]
        self._doc_lengths = np.array([len(t) for t in self._doc_tokens], dtype=float)
        self._avgdl = float(self._doc_lengths.mean()) or 1.0
        self._df = Counter(token for tokens in self._doc_tokens for token in set(tokens))
        self._n = len(documents)
        self.quarantined = [
            {"doc_id": d.doc_id, "risk_flags": _risk_flags(d)}
            for d in documents if _risk_flags(d)
        ]

    def _bm25(self, query_tokens: list[str], doc_index: int,
              document_frequency: Counter, corpus_size: int,
              average_length: float, k1: float = 1.5, b: float = 0.75) -> float:
        counts = Counter(self._doc_tokens[doc_index])
        length = self._doc_lengths[doc_index]
        score = 0.0
        for token in set(query_tokens):
            tf = counts[token]
            if not tf:
                continue
            df = document_frequency[token]
            idf = np.log(1 + (corpus_size - df + 0.5) / (df + 0.5))
            denom = tf + k1 * (1 - b + b * length / average_length)
            score += float(idf * tf * (k1 + 1) / denom)
        return score

    def retrieve(self, query: str, user_groups: set[str], top_k: int = 3,
                 min_score: float = 0.05, as_of: str | None = None) -> list[dict]:
        if not query or not query.strip():
            raise ValueError("Query cannot be empty")
        if not 1 <= top_k <= 20:
            raise ValueError("top_k must be between 1 and 20")
        if not 0 <= min_score <= 1:
            raise ValueError("min_score must be between 0 and 1")
        query_tokens = _tokens(query)
        if not query_tokens:
            raise ValueError("Query must contain searchable terms")
        reference_date = date.fromisoformat(as_of) if as_of else date.today()
        allowed = [
            i for i, doc in enumerate(self.documents)
            if doc.access_group in user_groups and _current(doc, reference_date)
        ]
        if not allowed:
            return []
        # Build the ranking corpus only from documents the caller may access.
        # Restricted documents cannot influence vocabulary or inverse-document-frequency scores.
        allowed_texts = [self.documents[i].title + " " + self.documents[i].text for i in allowed]
        local_vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
        local_matrix = local_vectorizer.fit_transform(allowed_texts)
        query_vector = local_vectorizer.transform([query])
        tfidf = cosine_similarity(query_vector, local_matrix).ravel()
        allowed_df = Counter(token for i in allowed for token in set(self._doc_tokens[i]))
        allowed_avgdl = float(np.mean([self._doc_lengths[i] for i in allowed])) or 1.0
        bm25 = np.array([
            self._bm25(query_tokens, i, allowed_df, len(allowed), allowed_avgdl)
            for i in allowed
        ], dtype=float)
        bm25_norm = bm25 / bm25.max() if bm25.max() > 0 else np.zeros_like(bm25)
        qset = set(query_tokens)
        coverage = np.array([
            len(qset.intersection(self._doc_tokens[i])) / max(1, len(qset))
            for i in allowed
        ])
        phrase = query.strip().lower()
        combined = 0.50 * bm25_norm + 0.35 * tfidf + 0.15 * coverage
        ranked = []
        for pos, idx in enumerate(allowed):
            doc = self.documents[idx]
            score = min(1.0, float(combined[pos]) + (0.03 if phrase in doc.text.lower() else 0.0))
            if score < min_score:
                continue
            excerpt, start, end = _best_excerpt(doc.text, qset)
            digest = hashlib.sha256(doc.text.encode("utf-8")).hexdigest()
            ranked.append({
                "doc_id": doc.doc_id, "title": doc.title, "excerpt": excerpt,
                "score": score, "source": doc.source, "version": doc.version,
                "char_start": start, "char_end": end, "document_sha256": digest,
                "retrieval": {"bm25": float(bm25_norm[pos]), "tfidf": float(tfidf[pos]),
                              "query_coverage": float(coverage[pos])},
            })
        ranked.sort(key=lambda hit: (-hit["score"], hit["doc_id"]))
        return ranked[:top_k]

    def answer(self, query: str, user_groups: set[str], top_k: int = 3,
               min_score: float = 0.05, as_of: str | None = None) -> dict:
        hits = self.retrieve(query, user_groups, top_k, min_score, as_of)
        if not hits:
            return {
                "answer": "Insufficient approved and authorized evidence was retrieved. Consult the current procedure owner.",
                "citations": [], "abstained": True,
                "execution_boundary": "retrieval_only_no_llm_no_network_actions",
            }
        evidence = [
            {"citation": f"[{h['doc_id']}]", "excerpt": h["excerpt"],
             "source": h["source"], "version": h["version"]}
            for h in hits
        ]
        answer = "Retrieved approved evidence: " + " ".join(
            f"[{h['doc_id']}] {h['excerpt']}" for h in hits
        ) + " Verify the source version and procedure owner before operational use."
        return {
            "answer": answer, "citations": hits, "evidence": evidence,
            "abstained": False,
            "execution_boundary": "extractive_retrieval_only_no_llm_no_network_actions",
        }


def load_documents(path: str | Path) -> list[Document]:
    docs = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                docs.append(Document(**item))
            except Exception as exc:
                raise ValueError(f"Invalid knowledge-base record at line {line_no}: {exc}") from exc
    if not docs:
        raise ValueError("Knowledge-base file contains no documents")
    return docs
