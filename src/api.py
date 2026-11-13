from fastapi import FastAPI, HTTPException

from src.incident_assistant import analyse_incident
from src.models import IncidentRequest
from src.routing import route_incident


app = FastAPI(
    title="Enterprise AI Incident Assistant",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/incidents/analyse")
def analyse_incident_endpoint(request: IncidentRequest):
    try:
        result = analyse_incident(request.incident)

        action = route_incident(result.severity)

        return {
            "summary": result.summary,
            "severity": result.severity,
            "category": result.category,
            "recommended_action": result.recommended_action,
            "system_action": action,
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error),
        ) from error