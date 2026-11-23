from src.incident_assistant import redact_sensitive_data


def test_sensitive_data_is_redacted():

    text = (
        "Customer arun@example.com reported an issue. "
        "password=Secret123 "
        "api_key=abcxyz123"
    )

    result = redact_sensitive_data(
        text
    )

    assert "arun@example.com" not in result
    assert "Secret123" not in result
    assert "abcxyz123" not in result

    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_SECRET]" in result