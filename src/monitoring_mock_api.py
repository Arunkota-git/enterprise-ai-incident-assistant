from fastapi import FastAPI, HTTPException


app = FastAPI(
    title="Mock Enterprise Monitoring API"
)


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


@app.get("/services/{service_name}/health")
def get_service_health(service_name: str):

    service = SERVICE_HEALTH.get(
        service_name.lower()
    )

    if service is None:
        raise HTTPException(
            status_code=404,
            detail=f"Service '{service_name}' not found",
        )

    return service

SERVICE_LOGS = {
    "payment-service": [
        {
            "timestamp": "2026-11-17T07:30:10Z",
            "level": "ERROR",
            "message": "Database connection timeout after 5000ms",
        },
        {
            "timestamp": "2026-11-17T07:30:15Z",
            "level": "ERROR",
            "message": "Payment transaction failed due to database timeout",
        },
        {
            "timestamp": "2026-11-17T07:31:02Z",
            "level": "WARN",
            "message": "Connection pool utilisation reached 95%",
        },
    ],
    "order-service": [
        {
            "timestamp": "2026-11-17T07:29:20Z",
            "level": "INFO",
            "message": "Order processed successfully",
        }
    ],
    "customer-service": [
        {
            "timestamp": "2026-11-17T07:28:45Z",
            "level": "INFO",
            "message": "Customer profile retrieved successfully",
        }
    ],
}


@app.get("/services/{service_name}/logs")
def get_recent_logs(service_name: str):

    logs = SERVICE_LOGS.get(
        service_name.lower()
    )

    if logs is None:
        raise HTTPException(
            status_code=404,
            detail=f"Logs for service '{service_name}' not found",
        )

    return {
        "service": service_name.lower(),
        "logs": logs,
    }

SERVICE_DEPLOYMENTS = {
    "payment-service": [
        {
            "version": "2.8.0",
            "deployed_at": "2026-11-17T07:10:00Z",
            "deployed_by": "payments-team",
            "status": "completed",
        },
        {
            "version": "2.7.4",
            "deployed_at": "2026-11-15T18:00:00Z",
            "deployed_by": "payments-team",
            "status": "completed",
        },
    ],
    "order-service": [
        {
            "version": "4.2.1",
            "deployed_at": "2026-11-16T10:00:00Z",
            "deployed_by": "orders-team",
            "status": "completed",
        }
    ],
    "customer-service": [],
}

@app.get("/services/{service_name}/deployments")
def get_recent_deployments(service_name: str):

    deployments = SERVICE_DEPLOYMENTS.get(
        service_name.lower()
    )

    if deployments is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Deployments for service "
                f"'{service_name}' not found"
            ),
        )

    return {
        "service": service_name.lower(),
        "deployments": deployments,
    }