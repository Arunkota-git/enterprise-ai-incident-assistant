from src.routing import route_incident


def test_critical_incident():
    result = route_incident("Critical")

    assert result == "PAGE_ON_CALL"


def test_high_incident():
    result = route_incident("High")

    assert result == "CREATE_URGENT_TICKET"


def test_medium_incident():
    result = route_incident("Medium")

    assert result == "ADD_TO_SUPPORT_QUEUE"


def test_low_incident():
    result = route_incident("Low")

    assert result == "LOG_AND_MONITOR"