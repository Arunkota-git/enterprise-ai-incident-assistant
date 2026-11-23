import httpx
from src.tools import get_service_health
from src.tools import normalize_service_name

class FakeResponse:
    status_code = 200

    def raise_for_status(self):
        pass

    def json(self):
        return {
            "service": "payment-service",
            "status": "degraded",
            "latency_ms": 820,
            "error_rate": 7.4,
            "active_instances": 5,
            "healthy_instances": 3,
        }


def test_get_service_health_known_service(monkeypatch):

    def fake_get(url, timeout):
        return FakeResponse()

    monkeypatch.setattr(
        "src.tools.httpx.get",
        fake_get,
    )

    result = get_service_health.invoke(
        {
            "service_name": "payment-service"
        }
    )

    assert result["service"] == "payment-service"
    assert result["status"] == "degraded"
    assert result["latency_ms"] == 820

def test_get_service_health_alias(monkeypatch):

    class FakeResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "service": "payment-service",
                "status": "degraded",
                "latency_ms": 820,
                "error_rate": 7.4,
                "active_instances": 5,
                "healthy_instances": 3,
            }

    def fake_get(url, timeout):
        assert "payment-service" in url
        return FakeResponse()

    monkeypatch.setattr(
        "src.tools.httpx.get",
        fake_get,
    )

    result = get_service_health.invoke(
        {
            "service_name": "payment-api"
        }
    )

    assert result["service"] == "payment-service"
    assert result["status"] == "degraded"

def test_get_service_health_unknown_service(monkeypatch):

    def fake_get(url, timeout):
        request = httpx.Request(
            "GET",
            url,
        )

        response = httpx.Response(
            status_code=404,
            request=request,
        )

        raise httpx.HTTPStatusError(
            "Service not found",
            request=request,
            response=response,
        )

    monkeypatch.setattr(
        "src.tools.httpx.get",
        fake_get,
    )

    result = get_service_health.invoke(
        {
            "service_name": "unknown-service"
        }
    )

    assert result["service"] == "unknown-service"
    assert result["status"] == "unknown"

from src.tools import normalize_service_name


def test_normalize_payment_api_with_space():

    result = normalize_service_name(
        "Payment API"
    )

    assert result == "payment-service"


def test_normalize_payment_api_with_hyphen():

    result = normalize_service_name(
        "payment-api"
    )

    assert result == "payment-service"


def test_normalize_payment_api_with_underscore():

    result = normalize_service_name(
        "payment_api"
    )

    assert result == "payment-service"


def test_normalize_service_name_case_insensitive():

    result = normalize_service_name(
        "PAYMENT API"
    )

    assert result == "payment-service"