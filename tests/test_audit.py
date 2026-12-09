import json

import pytest

from governed_rag.audit import AuditLog, ChainBroken


def test_chain_verifies_and_counts(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl")
    log.append("ingest", doc_id="a")
    log.append("query", principal="x")
    assert log.verify() == 2


def test_editing_an_entry_breaks_the_chain(tmp_path):
    path = tmp_path / "audit.jsonl"
    log = AuditLog(path)
    log.append("ingest", doc_id="a")
    log.append("query", principal="x")

    lines = path.read_text().splitlines()
    record = json.loads(lines[0])
    record["doc_id"] = "tampered"
    lines[0] = json.dumps(record, sort_keys=True)
    path.write_text("\n".join(lines) + "\n")

    with pytest.raises(ChainBroken):
        log.verify()
