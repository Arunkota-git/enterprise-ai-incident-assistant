import json
import logging
from typing import Any, TypedDict

from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy

from src.config import GEMINI_API_KEY, GEMINI_MODEL
from src.models import IncidentAnalysis
from src.tools import (
    get_service_health,
    get_recent_logs,
    get_recent_deployments,
    search_runbooks,
)


# =========================================================
# 1. Logging
# =========================================================

logger = logging.getLogger(__name__)


# =========================================================
# 2. Base Gemini model
# =========================================================

model = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    api_key=GEMINI_API_KEY,
    max_retries=2,
)


# =========================================================
# 3. Structured output model
# =========================================================

structured_model = model.with_structured_output(
    IncidentAnalysis,
    method="json_schema",
)


# =========================================================
# 4. Incident analysis prompt
# =========================================================

prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
You are an enterprise IT incident triage assistant.

Analyse the incident accurately.

Determine:
- a short summary
- severity: Low, Medium, High, or Critical
- technical category
- recommended immediate action

Use tool results as evidence when tools are available.

You have access to:
- live service health information
- recent application logs
- recent deployment information
- enterprise runbooks and operational procedures

Use live monitoring tools for current system evidence.

Use runbooks for approved investigation and operational guidance.

Do not invent monitoring information, root causes,
procedures, or system facts that were not provided
by the incident description or tool results.
""",
        ),
        (
            "human",
            "Incident:\n{incident}",
        ),
    ]
)


# =========================================================
# 5. Tools available to Gemini
# =========================================================

tools = [
    get_service_health,
    get_recent_logs,
    get_recent_deployments,
    search_runbooks,
]


# =========================================================
# 6. Tool registry
# =========================================================

tool_map = {
    tool.name: tool
    for tool in tools
}


# =========================================================
# 7. Tool-enabled Gemini model
# =========================================================

tool_enabled_model = model.bind_tools(
    tools,
    tool_choice="auto",
)


# =========================================================
# 8. Console formatting helpers
# =========================================================

def print_tools_requested(
    tool_calls: list,
) -> None:
    """
    Display tools selected by Gemini.
    """

    if not tool_calls:
        return

    print("\n" + "=" * 70)
    print("TOOLS REQUESTED BY AI")
    print("=" * 70)

    for index, tool_call in enumerate(
        tool_calls,
        start=1,
    ):
        print(
            f"\n{index}. {tool_call['name']}"
        )

        for key, value in tool_call["args"].items():
            print(
                f"   {key}: {value}"
            )


def print_tool_result(
    tool_name: str,
    result: dict,
) -> None:
    """
    Display tool results in a readable
    development/debugging format.
    """

    print("\n" + "-" * 70)
    print(
        tool_name
        .upper()
        .replace("_", " ")
    )
    print("-" * 70)

    # -----------------------------------------------------
    # Service unavailable
    # -----------------------------------------------------

    if result.get("status") == "unavailable":

        print(
            f"Service : "
            f"{result.get('service', 'Unknown')}"
        )

        print(
            "Status  : UNAVAILABLE"
        )

        print(
            f"Message : "
            f"{result.get('message', 'No message available')}"
        )

        return

    # -----------------------------------------------------
    # Service health
    # -----------------------------------------------------

    if tool_name == "get_service_health":

        print(
            f"Service           : "
            f"{result.get('service')}"
        )

        print(
            f"Status            : "
            f"{result.get('status')}"
        )

        print(
            f"Latency           : "
            f"{result.get('latency_ms')} ms"
        )

        print(
            f"Error Rate        : "
            f"{result.get('error_rate')}%"
        )

        print(
            f"Healthy Instances : "
            f"{result.get('healthy_instances')} / "
            f"{result.get('active_instances')}"
        )

    # -----------------------------------------------------
    # Recent logs
    # -----------------------------------------------------

    elif tool_name == "get_recent_logs":

        logs = result.get(
            "logs",
            [],
        )

        if not logs:

            print(
                result.get(
                    "message",
                    "No recent logs returned.",
                )
            )

            return

        for log in logs:

            timestamp = log.get(
                "timestamp"
            )

            level = log.get(
                "level",
                "INFO",
            )

            message = log.get(
                "message",
                "",
            )

            if timestamp:

                print(
                    f"[{timestamp}] "
                    f"[{level}] "
                    f"{message}"
                )

            else:

                print(
                    f"[{level}] "
                    f"{message}"
                )

    # -----------------------------------------------------
    # Recent deployments
    # -----------------------------------------------------

    elif tool_name == "get_recent_deployments":

        deployments = result.get(
            "deployments",
            [],
        )

        if not deployments:

            print(
                result.get(
                    "message",
                    "No recent deployments returned.",
                )
            )

            return

        for index, deployment in enumerate(
            deployments,
            start=1,
        ):

            print(
                f"\nDeployment {index}"
            )

            print(
                f"Version     : "
                f"{deployment.get('version')}"
            )

            print(
                f"Deployed At : "
                f"{deployment.get('deployed_at')}"
            )

            if deployment.get(
                "deployed_by"
            ):

                print(
                    f"Deployed By : "
                    f"{deployment.get('deployed_by')}"
                )

            if deployment.get(
                "status"
            ):

                print(
                    f"Status      : "
                    f"{deployment.get('status')}"
                )

    # -----------------------------------------------------
    # RAG / runbook search
    # -----------------------------------------------------

    elif tool_name == "search_runbooks":

        print(
            f"Query       : "
            f"{result.get('query')}"
        )

        print(
            f"Service     : "
            f"{result.get('service')}"
        )

        print(
            f"Environment : "
            f"{result.get('environment')}"
        )

        print(
            f"Results     : "
            f"{result.get('result_count')}"
        )

        results = result.get(
            "results",
            [],
        )

        if not results:

            print(
                "\nNo matching runbook content found."
            )

            return

        print()

        for index, item in enumerate(
            results,
            start=1,
        ):

            section = (
                item.get("section")
                or "Unknown Section"
            )

            subsection = item.get(
                "subsection"
            )

            print(
                f"{index}. {section}"
            )

            if subsection:

                print(
                    f"   Subsection : "
                    f"{subsection}"
                )

            print(
                f"   Similarity : "
                f"{item.get('score')}"
            )

            print(
                f"   Document   : "
                f"{item.get('document_id')}"
            )

            print(
                f"   Chunk      : "
                f"{item.get('chunk_index')}"
            )

    # -----------------------------------------------------
    # Generic fallback
    # -----------------------------------------------------

    else:

        print(
            json.dumps(
                result,
                indent=2,
            )
        )


# =========================================================
# 9. Tool executor
# =========================================================

def execute_tool_calls(
    ai_message,
) -> tuple[list[ToolMessage], list[str]]:
    """
    Execute every tool requested by Gemini.

    Returns:
        tool_messages:
            Tool results sent back to Gemini.

        unavailable_tools:
            Tools that could not access their
            external dependency.
    """

    tool_messages = []
    unavailable_tools = []

    for tool_call in ai_message.tool_calls:

        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        logger.info(
            "Executing tool: %s with args: %s",
            tool_name,
            tool_args,
        )

        selected_tool = tool_map.get(
            tool_name
        )

        if selected_tool is None:

            raise ValueError(
                f"Unknown tool requested: {tool_name}"
            )

        # -------------------------------------------------
        # Execute tool
        # -------------------------------------------------

        tool_result = selected_tool.invoke(
            tool_args
        )

        # -------------------------------------------------
        # Detect graceful tool failure
        # -------------------------------------------------

        if (
            tool_result.get("status")
            == "unavailable"
        ):

            unavailable_tools.append(
                tool_name
            )

            logger.warning(
                "Tool unavailable: %s",
                tool_name,
            )

        # -------------------------------------------------
        # Human-readable output
        # -------------------------------------------------

        print_tool_result(
            tool_name,
            tool_result,
        )

        # -------------------------------------------------
        # Logging
        # -------------------------------------------------

        logger.info(
            "Tool result: %s",
            tool_result,
        )

        logger.info(
            "Tool execution completed: %s",
            tool_name,
        )

        # -------------------------------------------------
        # Return tool evidence to Gemini
        # -------------------------------------------------

        tool_messages.append(
            ToolMessage(
                content=json.dumps(
                    tool_result
                ),
                tool_call_id=tool_call["id"],
            )
        )

    return (
        tool_messages,
        unavailable_tools,
    )


# =========================================================
# 10. LangGraph shared state
# =========================================================

class IncidentState(TypedDict):
    """
    Shared state passed between LangGraph nodes.
    """

    incident: str
    messages: list
    ai_message: Any
    unavailable_tools: list[str]
    result: Any


# =========================================================
# 11. LangGraph node: decide tools
# =========================================================

def decide_tools_node(
    state: IncidentState,
) -> dict:
    """
    Ask Gemini to analyse the incident
    and decide which tools are required.
    """

    logger.info(
        "LangGraph node started: decide_tools"
    )

    incident = state[
        "incident"
    ]

    # -----------------------------------------------------
    # Build initial messages
    # -----------------------------------------------------

    prompt_value = prompt.invoke(
        {
            "incident": incident,
        }
    )

    messages = (
        prompt_value.to_messages()
    )

    # -----------------------------------------------------
    # Ask Gemini which tools are required
    # -----------------------------------------------------

    ai_message = (
        tool_enabled_model.invoke(
            messages
        )
    )

    logger.info(
        "LangGraph tool calls requested: %s",
        ai_message.tool_calls,
    )

    print_tools_requested(
        ai_message.tool_calls
    )

    # -----------------------------------------------------
    # Preserve Gemini decision
    # -----------------------------------------------------

    messages.append(
        ai_message
    )

    logger.info(
        "LangGraph node completed: decide_tools"
    )

    return {
        "messages": messages,
        "ai_message": ai_message,
    }


# =========================================================
# 12. LangGraph node: execute tools
# =========================================================

def execute_tools_node(
    state: IncidentState,
) -> dict:
    """
    Execute all tools selected by Gemini.

    Tool failures that return status=unavailable
    are recorded but do not stop the workflow.
    """

    logger.info(
        "LangGraph node started: execute_tools"
    )

    ai_message = state[
        "ai_message"
    ]

    messages = state[
        "messages"
    ]

    # -----------------------------------------------------
    # Defensive check
    # -----------------------------------------------------

    if not ai_message.tool_calls:

        logger.info(
            "No tools requested"
        )

        return {
            "messages": messages,
            "unavailable_tools": [],
        }

    # -----------------------------------------------------
    # Execute requested tools
    # -----------------------------------------------------

    (
        tool_messages,
        unavailable_tools,
    ) = execute_tool_calls(
        ai_message
    )

    # -----------------------------------------------------
    # Add tool evidence to conversation history
    # -----------------------------------------------------

    updated_messages = (
        messages
        + tool_messages
    )

    if unavailable_tools:

        logger.warning(
            "Workflow continuing with unavailable tools: %s",
            unavailable_tools,
        )

    logger.info(
        "LangGraph node completed: execute_tools"
    )

    return {
        "messages": updated_messages,
        "unavailable_tools": unavailable_tools,
    }


# =========================================================
# 13. LangGraph node: final analysis
# =========================================================

def final_analysis_node(
    state: IncidentState,
) -> dict:
    """
    Produce the final structured incident analysis
    using all available evidence.

    If tools were unavailable, instruct Gemini
    to acknowledge the missing evidence.
    """

    logger.info(
        "LangGraph node started: final_analysis"
    )

    messages = state[
        "messages"
    ]

    unavailable_tools = state.get(
        "unavailable_tools",
        [],
    )

    # -----------------------------------------------------
    # Graceful-degradation instructions
    # -----------------------------------------------------

    availability_instruction = ""

    if unavailable_tools:

        unavailable_names = ", ".join(
            unavailable_tools
        )

        availability_instruction = (
            "Some operational evidence sources were "
            "unavailable during this investigation: "
            f"{unavailable_names}. "

            "Do not assume or invent information from "
            "those unavailable sources. "

            "Use the evidence that is available and "
            "reflect uncertainty where relevant. "
        )

        logger.warning(
            "Final analysis has incomplete evidence: %s",
            unavailable_names,
        )

    # -----------------------------------------------------
    # Final grounding instruction
    # -----------------------------------------------------

    final_instruction = HumanMessage(
        content=(
            "Using the original incident description "
            "and all tool results above, produce the "
            "final incident analysis. "

            f"{availability_instruction}"

            "Treat monitoring health, application logs, "
            "and deployment results as live operational "
            "evidence. "

            "Treat retrieved runbook content as approved "
            "operational guidance, not as proof of the "
            "current system state. "

            "Use runbook guidance when recommending "
            "investigation or remediation actions. "

            "Base conclusions only on supplied evidence. "

            "Do not claim that a deployment, configuration "
            "change, database issue, or another event caused "
            "the incident unless the supplied evidence "
            "directly supports that causal relationship. "

            "Temporal correlation alone is not proof "
            "of causation. "

            "If a recent deployment occurred before the "
            "incident, treat it as something to investigate "
            "unless evidence confirms it caused the issue. "

            "Do not invent missing monitoring data, "
            "root causes, procedures, deployment "
            "information, or system facts."
        )
    )

    final_messages = (
        messages
        + [final_instruction]
    )

    # -----------------------------------------------------
    # Generate structured final result
    # -----------------------------------------------------

    result = structured_model.invoke(
        final_messages
    )

    logger.info(
        "LangGraph node completed: final_analysis"
    )

    return {
        "messages": final_messages,
        "result": result,
    }


# =========================================================
# 14. LangGraph conditional routing
# =========================================================

def route_after_tool_decision(
    state: IncidentState,
) -> str:
    """
    Route to tool execution when Gemini
    requested tools.

    Otherwise proceed directly to final analysis.
    """

    ai_message = state[
        "ai_message"
    ]

    if ai_message.tool_calls:

        logger.info(
            "LangGraph route: execute_tools"
        )

        return "execute_tools"

    logger.info(
        "LangGraph route: final_analysis"
    )

    return "final_analysis"


# =========================================================
# 15. LangGraph retry policy
# =========================================================

retry_policy = RetryPolicy(
    max_attempts=3,
)


# =========================================================
# 16. Build LangGraph
# =========================================================

graph_builder = StateGraph(
    IncidentState
)


# ---------------------------------------------------------
# Register nodes
# ---------------------------------------------------------

graph_builder.add_node(
    "decide_tools",
    decide_tools_node,
    retry_policy=retry_policy,
)

graph_builder.add_node(
    "execute_tools",
    execute_tools_node,
    retry_policy=retry_policy,
)

graph_builder.add_node(
    "final_analysis",
    final_analysis_node,
    retry_policy=retry_policy,
)


# ---------------------------------------------------------
# START → decide_tools
# ---------------------------------------------------------

graph_builder.add_edge(
    START,
    "decide_tools",
)


# ---------------------------------------------------------
# decide_tools → execute_tools OR final_analysis
# ---------------------------------------------------------

graph_builder.add_conditional_edges(
    "decide_tools",
    route_after_tool_decision,
    {
        "execute_tools": "execute_tools",
        "final_analysis": "final_analysis",
    },
)


# ---------------------------------------------------------
# execute_tools → final_analysis
# ---------------------------------------------------------

graph_builder.add_edge(
    "execute_tools",
    "final_analysis",
)


# ---------------------------------------------------------
# final_analysis → END
# ---------------------------------------------------------

graph_builder.add_edge(
    "final_analysis",
    END,
)


# =========================================================
# 17. Compile LangGraph
# =========================================================

incident_graph = (
    graph_builder.compile()
)


# =========================================================
# 18. Public application function
# =========================================================

def analyse_incident(
    incident: str,
) -> IncidentAnalysis:
    """
    Analyse an enterprise incident using
    the LangGraph workflow.
    """

    if not incident.strip():

        raise ValueError(
            "Incident description cannot be empty"
        )

    logger.info(
        "Starting LangGraph incident analysis"
    )

    try:

        # -------------------------------------------------
        # Initial workflow state
        # -------------------------------------------------

        initial_state: IncidentState = {
            "incident": incident,
            "messages": [],
            "ai_message": None,
            "unavailable_tools": [],
            "result": None,
        }

        # -------------------------------------------------
        # Execute graph
        # -------------------------------------------------

        final_state = (
            incident_graph.invoke(
                initial_state
            )
        )

        result = final_state[
            "result"
        ]

        logger.info(
            "LangGraph incident analysis "
            "completed successfully"
        )

        return result

    except Exception as error:

        logger.exception(
            "LangGraph incident analysis failed"
        )

        raise RuntimeError(
            "Unable to analyse incident "
            "using the AI service"
        ) from error