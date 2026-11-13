from fastapi.testclient import TestClient

from src.api import app
from src.models import IncidentAnalysis


client = TestClient(app)


class FakeIncidentAssistant:
    @staticmethod
    def analyse_incident(incident: str):
        return IncidentAnalysis(
            summary="Payment outage affecting UK customers",
            severity="Critical",
            category="Payment Services",
            recommended_action="Escalate to the on-call team",
        )

def test_analyse_incident_endpoint(monkeypatch):
    from src import api

    monkeypatch.setattr(
        api,
        "analyse_incident",
        FakeIncidentAssistant.analyse_incident,
    )

    response = client.post(
        "/incidents/analyse",
        json={
            "incident": (
                "Customers are unable to complete card payments "
                "and all UK customers are affected."
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["severity"] == "Critical"
    assert data["system_action"] == "PAGE_ON_CALL"