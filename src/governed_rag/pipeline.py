"""The governed path: redact on ingest, authorise before ranking, audit both."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from .audit import AuditLog
from .policy import Document, Policy, Principal
from .redact import RedactionResult, redact
from .retriever import Index


@dataclass(frozen=True)
class Citation:
    doc_id: str
    classification: str


@dataclass(frozen=True)
class Answer:
    text: str
    citations: list[Citation] = field(default_factory=list)
    redactions: int = 0
    denied: int = 0


class GovernancePipeline:
    """Ingest documents, answer questions, and keep both provable.

    The answer step is intentionally a stub: swap `_compose` for a model call.
    Everything this repo is about — redaction, entitlements, audit — sits
    around that call and does not change with the model.
    """

    def __init__(self, principal: Principal, audit_path: str | Path,
                 policy: Policy | None = None) -> None:
        self.principal = principal
        self.policy = policy or Policy()
        self.audit = AuditLog(Path(audit_path))
        self.index = Index()
        self._docs: dict[str, Document] = {}

    def ingest(self, doc_id: str, text: str, classification: str = "public",
               groups: frozenset[str] = frozenset()) -> RedactionResult:
        result: RedactionResult = redact(text)
        doc = Document(doc_id=doc_id, classification=classification,
                       groups=frozenset(groups), text=result.text)
        self._docs[doc_id] = doc
        self.index.add(doc_id, doc.text)
        self.audit.append(
            "ingest",
            principal=self.principal.user_id,
            doc_id=doc_id,
            classification=classification,
            redactions=result.counts,
            text_sha256=hashlib.sha256(result.text.encode()).hexdigest(),
        )
        return result

    def query(self, question: str, top_k: int = 3) -> Answer:
        safe_question = redact(question)
        allowed = self.policy.filter(self.principal, list(self._docs.values()))
        allowed_ids = [d.doc_id for d in allowed]

        hits = self.index.search(safe_question.text, candidates=allowed_ids)[:top_k]
        citations = [Citation(h.doc_id, self._docs[h.doc_id].classification) for h in hits]

        answer = self._compose(safe_question.text, citations)
        self.audit.append(
            "query",
            principal=self.principal.user_id,
            question_sha256=hashlib.sha256(safe_question.text.encode()).hexdigest(),
            retrieved=[c.doc_id for c in citations],
            denied=len(self._docs) - len(allowed_ids),
            redactions=safe_question.total,
        )
        return Answer(
            text=answer,
            citations=citations,
            redactions=safe_question.total,
            denied=len(self._docs) - len(allowed_ids),
        )

    @staticmethod
    def _compose(question: str, citations: list[Citation]) -> str:
        if not citations:
            return "No accessible sources matched."
        ids = ", ".join(c.doc_id for c in citations)
        return f"Answer grounded in: {ids}."
