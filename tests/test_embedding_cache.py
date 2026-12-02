
import json

from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.incident_assistant import (
    redact_sensitive_data,
    execute_tool_calls,
    tool_map,
)


# =========================================================
# 1. Sensitive Data Redaction
# =========================================================

def test_sensitive_data_is_redacted():

    text = (
        "Customer arun@example.com reported an issue. "
        "password=Secret123 "
        "api_key=abcxyz123"
    )

    result = redact_sensitive_data(text)

    assert "arun@example.com" not in result
    assert "Secret123" not in result
    assert "abcxyz123" not in result

    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_SECRET]" in result


# =========================================================
# 2. Parallel Tool Execution
# =========================================================

def test_tools_execute_concurrently(monkeypatch):

    tool_names = [
        "get_service_health",
        "get_recent_logs",
        "get_recent_deployments",
        "search_runbooks",
    ]

    # All four tools must reach this point concurrently.
    barrier = Barrier(4, timeout=5)

    def mock_tool_execution(args):

        barrier.wait()

        return {
            "status": "success",
            "service": args["service_name"],
        }

    mock_tools = {}

    for tool_name in tool_names:

        mock_tool = Mock()

        mock_tool.invoke.side_effect = (
            mock_tool_execution
        )

        monkeypatch.setitem(
            tool_map,
            tool_name,
            mock_tool,
        )

        mock_tools[tool_name] = mock_tool

    ai_message = SimpleNamespace(
        tool_calls=[
            {
                "name": tool_name,
                "args": {
                    "service_name": "payment-service"
                },
                "id": f"call-{index}",
            }
            for index, tool_name in enumerate(
                tool_names
            )
        ]
    )

    messages, unavailable_tools = (
        execute_tool_calls(ai_message)
    )

    assert len(messages) == 4
    assert unavailable_tools == []

    # Preserve the original tool-call order.
    assert [
        message.tool_call_id
        for message in messages
    ] == [
        "call-0",
        "call-1",
        "call-2",
        "call-3",
    ]

    for mock_tool in mock_tools.values():

        mock_tool.invoke.assert_called_once_with(
            {"service_name": "payment-service"}
        )


# =========================================================
# 3. Graceful Degradation
# =========================================================

def test_unavailable_tool_is_recorded(monkeypatch):

    mock_tool = Mock()

    mock_tool.invoke.return_value = {
        "status": "unavailable",
        "message": "Monitoring API unavailable",
    }

    monkeypatch.setitem(
        tool_map,
        "get_service_health",
        mock_tool,
    )

    ai_message = SimpleNamespace(
        tool_calls=[
            {
                "name": "get_service_health",
                "args": {
                    "service_name": "payment-service"
                },
                "id": "call-health",
            }
        ]
    )

    messages, unavailable_tools = (
        execute_tool_calls(ai_message)
    )

    assert len(messages) == 1

    assert unavailable_tools == [
        "get_service_health"
    ]

    result = json.loads(
        messages[0].content
    )

    assert result["status"] == "unavailable"


# =========================================================
# 4. Tool Security
# =========================================================

def test_unknown_tool_is_rejected():

    ai_message = SimpleNamespace(
        tool_calls=[
            {
                "name": "unauthorised_tool",
                "args": {},
                "id": "call-unknown",
            }
        ]
    )

    with pytest.raises(
        ValueError,
        match="Unknown tool requested",
    ):

        execute_tool_calls(ai_message)
