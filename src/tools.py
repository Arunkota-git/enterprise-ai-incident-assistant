import re

import httpx
from langchain_core.tools import tool

from src.config import MONITORING_API_URL
from src.services.knowledge_service import (
    search_runbook_knowledge,
)


# ---------------------------------------------------------
# 1. Service aliases
# ---------------------------------------------------------

SERVICE_ALIASES = {
    # Payment
    "payment-api": "payment-service",
    "payments-api": "payment-service",
    "payment": "payment-service",
    "payments": "payment-service",
    "payment-service": "payment-service",

    # Order
    "order-api": "order-service",
    "orders-api": "order-service",
    "order": "order-service",
    "orders": "order-service",
    "order-service": "order-service",

    # Customer
    "customer-api": "customer-service",
    "customers-api": "customer-service",
    "customer": "customer-service",
    "customers": "customer-service",
    "customer-service": "customer-service",
}


# ---------------------------------------------------------
# 2. Service-name normalisation
# ---------------------------------------------------------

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

    normalized = (
        service_name
        .strip()
        .lower()
    )

    # Convert spaces and underscores to hyphens.
    #
    # Payment API
    # payment_api
    #
    # become:
    #
    # payment-api

    normalized = re.sub(
        r"[\s_]+",
        "-",
        normalized,
    )

    # Remove repeated hyphens if present.

    normalized = re.sub(
        r"-+",
        "-",
        normalized,
    )

    # Convert known aliases to canonical service names.

    return SERVICE_ALIASES.get(
        normalized,
        normalized,
    )


# ---------------------------------------------------------
# 3. Service health tool
# ---------------------------------------------------------

@tool
def get_service_health(
    service_name: str,
) -> dict:
    """
    Get current health and monitoring metrics
    for an enterprise service.

    Use this tool when investigating service availability,
    latency, error rates, unhealthy instances, or general
    service degradation.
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
                    f"No monitoring data found for "
                    f"'{canonical_name}'."
                ),
            }

        raise

    except httpx.RequestError as error:

        return {
            "service": canonical_name,
            "status": "unavailable",
            "message": (
                "Monitoring service could not be reached."
            ),
            "error": str(error),
        }


# ---------------------------------------------------------
# 4. Recent logs tool
# ---------------------------------------------------------

@tool
def get_recent_logs(
    service_name: str,
) -> dict:
    """
    Get recent application logs for an enterprise service.

    Use this tool when investigating errors, exceptions,
    failures, timeouts, database problems, dependency
    problems, or when the cause of an incident needs
    investigation.
    """

    canonical_name = normalize_service_name(
        service_name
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


# ---------------------------------------------------------
# 5. Recent deployments tool
# ---------------------------------------------------------

@tool
def get_recent_deployments(
    service_name: str,
) -> dict:
    """
    Get recent deployments for an enterprise service.

    Use this tool when investigating whether a recent
    release, deployment, configuration change, or version
    update may have contributed to an incident.
    """

    canonical_name = normalize_service_name(
        service_name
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


# ---------------------------------------------------------
# 6. Runbook / RAG search tool
# ---------------------------------------------------------

@tool
def search_runbooks(
    query: str,
    service_name: str,
    k: int = 3,
) -> dict:
    """
    Search enterprise incident runbooks and
    operational procedures.

    Use this tool when an incident requires internal
    operational guidance, investigation procedures,
    troubleshooting steps, rollback guidance, security
    guidance, or recommended actions.

    This tool returns internal runbook evidence.

    It does not return live monitoring data.

    Use service_name to restrict retrieval to the affected
    enterprise service.
    """

    canonical_name = normalize_service_name(
        service_name
    )

    return search_runbook_knowledge(
        query=query,
        service=canonical_name,
        environment="production",
        k=k,
    )