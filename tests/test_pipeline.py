from governed_rag import GovernancePipeline, Principal


def build(tmp_path, clearance="internal"):
    pipe = GovernancePipeline(
        principal=Principal("ana", clearance=clearance),
        audit_path=tmp_path / "audit.jsonl",
    )
    pipe.ingest("policy-1", "Retention policy: balances are kept for seven years.",
                classification="internal")
    pipe.ingest("salary-band", "Restricted: director salary band is confidential data.",
                classification="restricted")
    return pipe


def test_restricted_documents_are_never_retrieved_or_cited(tmp_path):
    pipe = build(tmp_path)
    answer = pipe.query("what is the director salary band")
    assert "salary-band" not in [c.doc_id for c in answer.citations]
    assert answer.denied >= 1


def test_entitled_user_gets_the_document(tmp_path):
    pipe = GovernancePipeline(
        principal=Principal("cfo", clearance="restricted"),
        audit_path=tmp_path / "audit.jsonl",
    )
    pipe.ingest("salary-band", "Director salary band is confidential.", classification="restricted")
    answer = pipe.query("director salary band")
    assert [c.doc_id for c in answer.citations] == ["salary-band"]


def test_audit_log_holds_no_raw_identifiers(tmp_path):
    pipe = build(tmp_path)
    pipe.ingest("contact", "Escalate to jane.doe@example.com on 07932 705108.",
                classification="internal")
    pipe.query("who do I escalate to")
    raw = (tmp_path / "audit.jsonl").read_text()
    assert "jane.doe@example.com" not in raw
    assert "07932 705108" not in raw
    assert pipe.audit.verify() >= 3
