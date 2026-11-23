import truststore

truststore.inject_into_ssl()

import logging
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.incident_assistant import analyse_incident
from src.models import IncidentAnalysis


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s "
        "%(levelname)s "
        "%(name)s "
        "%(message)s"
    ),
)

logger = logging.getLogger(__name__)


app = FastAPI(
    title="Enterprise AI Incident Assistant",
    version="1.0.0",
)


class IncidentRequest(BaseModel):
    incident_id: str = Field(
        min_length=1
    )

    description: str = Field(
        min_length=10
    )


class IncidentResponse(BaseModel):
    incident_id: str
    analysis: IncidentAnalysis


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }


@app.post(
    "/incidents/analyse",
    response_model=IncidentResponse,
)
def analyse_incident_endpoint(
    request: IncidentRequest,
):

    start_time = time.perf_counter()

    logger.info(
        "Incident analysis request started "
        "incident_id=%s",
        request.incident_id,
    )

    try:

        result = analyse_incident(
            incident=request.description,
            thread_id=request.incident_id,
        )

        duration_ms = (
            time.perf_counter()
            - start_time
        ) * 1000

        logger.info(
            "Incident analysis request completed "
            "incident_id=%s "
            "duration_ms=%.2f",
            request.incident_id,
            duration_ms,
        )

        return IncidentResponse(
            incident_id=request.incident_id,
            analysis=result,
        )

    except ValueError as error:

        duration_ms = (
            time.perf_counter()
            - start_time
        ) * 1000

        logger.warning(
            "Incident request rejected "
            "incident_id=%s "
            "duration_ms=%.2f",
            request.incident_id,
            duration_ms,
        )

        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except RuntimeError as error:

        duration_ms = (
            time.perf_counter()
            - start_time
        ) * 1000

        logger.exception(
            "Incident analysis failed "
            "incident_id=%s "
            "duration_ms=%.2f",
            request.incident_id,
            duration_ms,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "AI incident analysis "
                "service unavailable"
            ),
        ) from error