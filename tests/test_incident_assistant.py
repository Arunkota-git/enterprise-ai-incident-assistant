import pytest

from src import incident_assistant


class FakeFailingChain:
    def invoke(self, data):
        raise Exception("Simulated Gemini failure")


def test_analyse_incident_handles_ai_failure(monkeypatch):
    monkeypatch.setattr(
        incident_assistant,
        "chain",
        FakeFailingChain(),
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to analyse incident using the AI service",
    ):
        incident_assistant.analyse_incident(
            "Payment service is unavailable"
        )