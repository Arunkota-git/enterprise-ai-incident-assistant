from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api import app
from src.models import IncidentAnalysis


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok"
    }


@patch("src.api.analyse_incident")
def test_analyse_incident_endpoint(
    mock_analyse_incident,
):
    mock_analyse_incident.return_value = IncidentAnalysis(
        summary="Payment API is returning 503 errors.",
        severity="High",
        category="Database Connection Timeout",
        recommended_action="Check database connectivity.",
        system_action="CREATE_URGENT_TICKET",
    )

    response = client.post(
        "/incidents/analyse",
        json={
            "incident_id": "INC-10042",
            "description": (
                "Payment API is returning HTTP 503 errors "
                "and database requests are timing out."
            ),
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident_id"] == "INC-10042"
    assert data["analysis"]["severity"] == "High"
    assert (
        data["analysis"]["system_action"]
        == "CREATE_URGENT_TICKET"
    )


def test_invalid_incident_request():
    response = client.post(
        "/incidents/analyse",
        json={
            "incident_id": "",
            "description": "short",
        },
    )

    assert response.status_code == 422


@patch("src.api.analyse_incident")
def test_ai_service_failure(
    mock_analyse_incident,
):
    mock_analyse_incident.side_effect = RuntimeError(
        "Gemini unavailable"
    )

    response = client.post(
        "/incidents/analyse",
        json={
            "incident_id": "INC-10043",
            "description": (
                "Payment service is unavailable "
                "for multiple customers."
            ),
        },
    )

    assert response.status_code == 503