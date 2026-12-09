"""Small, dependency-free TF-IDF retriever.

Deliberately not a vector database: this repo is about the governance
envelope around retrieval, and a 60-line scorer keeps the example runnable
offline with no external services.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenise(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


@dataclass
class Hit:
    doc_id: str
    score: float


class Index:
    def __init__(self) -> None:
        self._docs: dict[str, Counter[str]] = {}
        self._df: Counter[str] = Counter()

    def add(self, doc_id: str, text: str) -> None:
        tokens = Counter(tokenise(text))
        self._docs[doc_id] = tokens
        for term in tokens:
            self._df[term] += 1

    def __len__(self) -> int:
        return len(self._docs)

    def search(self, query: str, candidates: list[str] | None = None) -> list[Hit]:
        terms = tokenise(query)
        if not terms or not self._docs:
            return []
        pool = candidates if candidates is not None else list(self._docs)
        n = len(self._docs)
        hits: list[Hit] = []
        for doc_id in pool:
            counts = self._docs.get(doc_id)
            if not counts:
                continue
            score = 0.0
            for term in set(terms):
                tf = counts.get(term, 0)
                if not tf:
                    continue
                idf = math.log((1 + n) / (1 + self._df[term])) + 1
                score += (1 + math.log(tf)) * idf
            if score > 0:
                hits.append(Hit(doc_id=doc_id, score=round(score, 4)))
        return sorted(hits, key=lambda h: (-h.score, h.doc_id))
