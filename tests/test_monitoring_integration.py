from src.tools import get_service_health


def test_monitoring_api_integration():

    result = get_service_health.invoke(
        {
            "service_name": "payment-service"
        }
    )

    assert result["service"] == "payment-service"
    assert result["status"] == "degraded"
    assert result["latency_ms"] == 820
    assert result["error_rate"] == 7.4