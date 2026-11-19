import httpx
from langchain_core.tools import tool
from src.config import MONITORING_API_URL
from src.services.knowledge_service import (
    search_runbook_knowledge,
)
import re


SERVICE_HEALTH = {
    "payment-service": {
        "service": "payment-service",
        "status": "degraded",
        "latency_ms": 820,
        "error_rate": 7.4,
        "active_instances": 5,
        "healthy_instances": 3,
    },
    "order-service": {
        "service": "order-service",
        "status": "healthy",
        "latency_ms": 145,
        "error_rate": 0.3,
        "active_instances": 6,
        "healthy_instances": 6,
    },
    "customer-service": {
        "service": "customer-service",
        "status": "healthy",
        "latency_ms": 110,
        "error_rate": 0.1,
        "active_instances": 4,
        "healthy_instances": 4,
    },
}


import re


SERVICE_ALIASES = {
    "payment-api": "payment-service",
    "payments-api": "payment-service",
    "payment": "payment-service",
    "payments": "payment-service",
    "payment-service": "payment-service",

    "order-api": "order-service",
    "orders-api": "order-service",
    "order": "order-service",
    "orders": "order-service",
    "order-service": "order-service",

    "customer-api": "customer-service",
    "customers-api": "customer-service",
    "customer": "customer-service",
    "customers": "customer-service",
    "customer-service": "customer-service",
}


def normalize_service_name(
    service_name: str,
) -> str:
    """
    Convert natural-language service names into
    canonical enterprise service identifiers.

    Examples:
        Payment API
        payment_api
        payment-api
        PAYMENT API

    all become:
        payment-service
    """

    normalized = service_name.strip().lower()

    # Convert spaces and underscores to hyphens
    normalized = re.sub(
        r"[\s_]+",
        "-",
        normalized,
    )

    # Remove repeated hyphens
    normalized = re.sub(
        r"-+",
        "-",
        normalized,
    )

    return SERVICE_ALIASES.get(
        normalized,
        normalized,
    )


@tool
def get_service_health(service_name: str) -> dict:
    """
    Get the current health and monitoring metrics for an enterprise service.
    """

    canonical_name = normalize_service_name(
    service_name
    )

    url = (
        f"{MONITORING_API_URL}/"
        f"services/{canonical_name}/health"
    )

    try:
        response = httpx.get(
            url,
            timeout=5.0,
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return {
                "service": canonical_name,
                "status": "unknown",
                "message": (
                    f"No monitoring data found for '{canonical_name}'."
                ),
            }

        raise

    except httpx.RequestError as error:
        return {
            "service": canonical_name,
            "status": "unavailable",
            "message": "Monitoring service could not be reached.",
            "error": str(error),
        }


@tool
def get_recent_logs(service_name: str) -> dict:
    """
    Get recent application logs for an enterprise service.

    Use this tool when investigating errors, exceptions, failures,
    timeouts, database problems, dependency problems, or when the
    cause of an incident needs investigation.
    """

    normalized_name = service_name.strip().lower()

    canonical_name = SERVICE_ALIASES.get(
        normalized_name,
        normalized_name,
    )

    url = (
        f"{MONITORING_API_URL}/"
        f"services/{canonical_name}/logs"
    )

    try:
        response = httpx.get(
            url,
            timeout=5.0,
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPStatusError as error:

        if error.response.status_code == 404:
            return {
                "service": canonical_name,
                "status": "unknown",
                "message": (
                    f"No recent logs found for "
                    f"'{canonical_name}'."
                ),
            }

        raise

    except httpx.RequestError as error:

        return {
            "service": canonical_name,
            "status": "unavailable",
            "message": (
                "Monitoring log service could not be reached."
            ),
            "error": str(error),
        }


@tool
def get_recent_deployments(service_name: str) -> dict:
    """
    Get recent deployments for an enterprise service.

    Use this tool when investigating whether a recent release,
    deployment, configuration change, or version update may have
    contributed to an incident.
    """

    normalized_name = service_name.strip().lower()

    canonical_name = SERVICE_ALIASES.get(
        normalized_name,
        normalized_name,
    )

    url = (
        f"{MONITORING_API_URL}/"
        f"services/{canonical_name}/deployments"
    )

    try:
        response = httpx.get(
            url,
            timeout=5.0,
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPStatusError as error:

        if error.response.status_code == 404:
            return {
                "service": canonical_name,
                "status": "unknown",
                "message": (
                    f"No deployment information found for "
                    f"'{canonical_name}'."
                ),
            }

        raise

    except httpx.RequestError as error:

        return {
            "service": canonical_name,
            "status": "unavailable",
            "message": (
                "Deployment information service "
                "could not be reached."
            ),
            "error": str(error),
        }

@tool
def search_runbooks(
    query: str,
    service_name: str,
    k: int = 3,
) -> dict:
    """
    Search enterprise incident runbooks and operational procedures.

    Use this tool when an incident requires internal operational
    guidance, investigation procedures, troubleshooting steps,
    rollback guidance, security guidance, or recommended actions.

    This tool returns internal runbook evidence.
    It does not return live monitoring data.

    Use service_name to restrict retrieval to the affected
    enterprise service.
    """

    normalized_name = (
        service_name
        .strip()
        .lower()
    )

    canonical_name = SERVICE_ALIASES.get(
        normalized_name,
        normalized_name,
    )

    return search_runbook_knowledge(
        query=query,
        service=canonical_name,
        environment="production",
        k=k,
    )