from governed_rag.policy import Document, Policy, Principal


def test_clearance_denies_by_default():
    policy = Policy()
    analyst = Principal("ana", clearance="internal")
    board_paper = Document("board-paper", classification="restricted")
    assert policy.can_read(analyst, board_paper) is False


def test_group_membership_is_required_when_set():
    policy = Policy()
    user = Principal("ben", clearance="confidential", groups=frozenset({"risk"}))
    assert policy.can_read(user, Document("d1", "confidential", frozenset({"risk"})))
    assert not policy.can_read(user, Document("d2", "confidential", frozenset({"legal"})))


def test_filter_records_denials():
    policy = Policy()
    user = Principal("cy", clearance="public")
    docs = [Document("open", "public"), Document("secret", "restricted")]
    kept = policy.filter(user, docs)
    assert [d.doc_id for d in kept] == ["open"]
    assert policy.denials == ["cy:secret"]
