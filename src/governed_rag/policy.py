"""Entitlement checks applied before retrieval.

The gate runs on the candidate set, before scoring. A document the caller
cannot see is never ranked, never cited and never passed to a model.
"""
from __future__ import annotations

from dataclasses import dataclass, field

CLEARANCE_ORDER = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}


class AccessDenied(Exception):
    """Raised when a principal may not read a document."""


@dataclass(frozen=True)
class Principal:
    user_id: str
    clearance: str = "public"
    groups: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if self.clearance not in CLEARANCE_ORDER:
            raise ValueError(f"unknown clearance: {self.clearance}")


@dataclass(frozen=True)
class Document:
    doc_id: str
    classification: str = "public"
    groups: frozenset[str] = frozenset()  # empty == open to all
    text: str = ""

    def __post_init__(self) -> None:
        if self.classification not in CLEARANCE_ORDER:
            raise ValueError(f"unknown classification: {self.classification}")


@dataclass
class Policy:
    """Deny by default; grant on clearance and, if set, group membership."""

    id: str = "default"
    audit_denials: bool = True
    _denied: list[str] = field(default_factory=list, repr=False)

    def can_read(self, principal: Principal, doc: Document) -> bool:
        if CLEARANCE_ORDER[principal.clearance] < CLEARANCE_ORDER[doc.classification]:
            return False
        if doc.groups and not (doc.groups & principal.groups):
            return False
        return True

    def filter(self, principal: Principal, docs: list[Document]) -> list[Document]:
        allowed: list[Document] = []
        for d in docs:
            if self.can_read(principal, d):
                allowed.append(d)
            elif self.audit_denials:
                self._denied.append(f"{principal.user_id}:{d.doc_id}")
        return allowed

    def require(self, principal: Principal, doc: Document) -> None:
        if not self.can_read(principal, doc):
            raise AccessDenied(f"{principal.user_id} may not read {doc.doc_id}")

    @property
    def denials(self) -> list[str]:
        return list(self._denied)
