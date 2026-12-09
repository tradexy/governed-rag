from governed_rag.redact import redact


def test_redacts_email_and_phone_deterministically():
    text = "Contact jane.doe@example.com or 07932 705108 about the account."
    first = redact(text)
    second = redact(text)

    assert "jane.doe@example.com" not in first.text
    assert "07932 705108" not in first.text
    assert "[EMAIL_1]" in first.text
    assert "[PHONE_1]" in first.text
    assert first.text == second.text  # stable placeholders matter for audit


def test_card_requires_luhn():
    valid = "4111 1111 1111 1111"      # passes Luhn
    invalid = "4111 1111 1111 1112"
    assert "[CARD_1]" in redact(f"card {valid}").text
    assert "[CARD_1]" not in redact(f"card {invalid}").text


def test_counts_report_what_was_removed():
    result = redact("a@b.com and c@d.com")
    assert result.counts["EMAIL"] == 2
    assert result.total == 2
