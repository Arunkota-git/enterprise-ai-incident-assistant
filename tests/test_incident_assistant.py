import pytest

from src import incident_assistant


class FakeFailingModel:
    def invoke(self, messages):
        raise Exception("AI service unavailable")


def test_analyse_incident_handles_ai_failure(monkeypatch):

    monkeypatch.setattr(
        incident_assistant,
        "tool_enabled_model",
        FakeFailingModel(),
    )

    with pytest.raises(
        RuntimeError,
        match="Unable to analyse incident using the AI service",
    ):
        incident_assistant.analyse_incident(
            "Payment service is unavailable"
        )