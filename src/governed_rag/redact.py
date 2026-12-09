"""Deterministic PII redaction applied before anything is indexed.

Redaction happens at ingestion, not at answer time. Text that never reaches
the index cannot leak, and the audit log never records raw identifiers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Ordered: most specific first so a card number is not eaten by the phone rule.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b")),
    ("NI", re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
    ("PHONE", re.compile(r"\b(?:\+44\s?|0)(?:\d\s?){9,10}\b")),
    ("POSTCODE", re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b")),
]


@dataclass(frozen=True)
class RedactionResult:
    text: str
    counts: dict[str, int]

    @property
    def total(self) -> int:
        return sum(self.counts.values())


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def redact(text: str) -> RedactionResult:
    """Replace identifiers with stable placeholders.

    Placeholders are numbered per type in order of appearance, so the same
    input always produces the same output — which matters when auditing.
    """
    counts: dict[str, int] = {}
    out = text

    for label, pattern in _PATTERNS:
        if label == "CARD":
            def _card(match: re.Match[str]) -> str:
                digits = re.sub(r"\D", "", match.group(0))
                if len(digits) < 13 or not _luhn_ok(digits):
                    return match.group(0)
                counts[label] = counts.get(label, 0) + 1
                return f"[{label}_{counts[label]}]"
            out = pattern.sub(_card, out)
            continue

        def _sub(match: re.Match[str], label: str = label) -> str:
            counts[label] = counts.get(label, 0) + 1
            return f"[{label}_{counts[label]}]"

        out = pattern.sub(_sub, out)

    return RedactionResult(text=out, counts=counts)
