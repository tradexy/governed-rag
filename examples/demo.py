"""End-to-end demonstration of the governed path.

Run: python examples/demo.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from governed_rag import GovernancePipeline, Principal  # noqa: E402

DOCS = [
    ("retention-policy",  "internal",     "Client records are retained for seven years, then destroyed."),
    ("escalation-guide",  "internal",     "Escalate to jane.doe@example.com or 07932 705108 for settlement breaks."),
    ("board-minutes",     "restricted",   "The board approved the acquisition of Northwind for 42 million."),
]


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        audit = Path(tmp) / "audit.jsonl"

        analyst = GovernancePipeline(Principal("analyst", clearance="internal"), audit)
        for doc_id, classification, text in DOCS:
            result = analyst.ingest(doc_id, text, classification=classification)
            print(f"ingest {doc_id:<18} [{classification}] redactions={result.total}")

        answer = analyst.query("how long do we keep client records and where do I escalate?")
        print("\nanalyst answer:", answer.text)
        print("citations:", [c.doc_id for c in answer.citations])
        print(f"withheld from analyst: {answer.denied} document(s)")

        director = GovernancePipeline(Principal("director", clearance="restricted"), audit)
        for doc_id, classification, text in DOCS:
            director.ingest(doc_id, text, classification=classification)
        answer = director.query("what did the board approve?")
        print("\ndirector answer:", answer.text)
        print("citations:", [c.doc_id for c in answer.citations])

        print(f"\naudit entries verified: {analyst.audit.verify()}")


if __name__ == "__main__":
    main()
