import json
import logging

from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import GEMINI_API_KEY, GEMINI_MODEL
from src.models import IncidentAnalysis
from src.tools import (
    get_service_health,
    get_recent_logs,
    get_recent_deployments,
    search_runbooks,
)


logger = logging.getLogger(__name__)


# ---------------------------------------------------------
# 1. Base LLM
# ---------------------------------------------------------

model = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    api_key=GEMINI_API_KEY,
    max_retries=2,
)


# ---------------------------------------------------------
# 2. Structured output model
# ---------------------------------------------------------

structured_model = model.with_structured_output(
    IncidentAnalysis,
    method="json_schema",
)


# ---------------------------------------------------------
# 3. Incident analysis prompt
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# 4. Tools available to Gemini
# ---------------------------------------------------------

tools = [
    get_service_health,
    get_recent_logs,
    get_recent_deployments,
    search_runbooks,
]


# ---------------------------------------------------------
# 5. Tool registry
# ---------------------------------------------------------

tool_map = {
    tool.name: tool
    for tool in tools
}


# ---------------------------------------------------------
# 6. Tool-enabled Gemini model
# ---------------------------------------------------------

tool_enabled_model = model.bind_tools(
    tools,
    tool_choice="auto",
)


# ---------------------------------------------------------
# 7. Structured-output chain
# ---------------------------------------------------------

chain = prompt | structured_model


# ---------------------------------------------------------
# 8. Tool executor
# ---------------------------------------------------------

def execute_tool_calls(ai_message):
    """
    Execute every tool requested by Gemini and convert
    the results into ToolMessage objects.
    """

    tool_messages = []

    for tool_call in ai_message.tool_calls:

        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        logger.info(
            "Executing tool: %s with args: %s",
            tool_name,
            tool_args,
        )

        selected_tool = tool_map.get(tool_name)

        if selected_tool is None:
            raise ValueError(
                f"Unknown tool requested: {tool_name}"
            )

        tool_result = selected_tool.invoke(
            tool_args
        )

        logger.info(
            "Tool result: %s",
            tool_result,
        )

        logger.info(
            "Tool execution completed: %s",
            tool_name,
        )

        tool_messages.append(
            ToolMessage(
                content=json.dumps(tool_result),
                tool_call_id=tool_call["id"],
            )
        )

    return tool_messages


# ---------------------------------------------------------
# 9. Main incident analysis workflow
# ---------------------------------------------------------

def analyse_incident(
    incident: str,
) -> IncidentAnalysis:

    logger.info(
        "Starting incident analysis"
    )

    try:

        # -------------------------------------------------
        # STEP 1:
        # Convert the incident prompt into messages
        # -------------------------------------------------

        prompt_value = prompt.invoke(
            {
                "incident": incident,
            }
        )

        messages = prompt_value.to_messages()


        # -------------------------------------------------
        # STEP 2:
        # Let Gemini decide which tools are required
        # -------------------------------------------------

        ai_message = tool_enabled_model.invoke(
            messages
        )

        logger.info(
            "Tool calls requested by AI: %s",
            ai_message.tool_calls,
        )

        # Temporary visibility while learning/debugging
        print(
            "TOOL CALLS:",
            ai_message.tool_calls,
        )


        # -------------------------------------------------
        # STEP 3:
        # Preserve Gemini's AIMessage
        # -------------------------------------------------

        messages.append(
            ai_message
        )


        # -------------------------------------------------
        # STEP 4:
        # Execute tools if Gemini requested them
        # -------------------------------------------------

        if ai_message.tool_calls:

            logger.info(
                "AI requested %s tool call(s)",
                len(ai_message.tool_calls),
            )

            tool_messages = execute_tool_calls(
                ai_message
            )

            messages.extend(
                tool_messages
            )


            # ---------------------------------------------
            # STEP 5:
            # Ask Gemini to reason over all evidence
            # ---------------------------------------------

            messages.append(
                HumanMessage(
                    content=(
                        "Using the original incident description "
                        "and all tool results above, produce the "
                        "final incident analysis. "

                        "Treat monitoring health, application logs, "
                        "and deployment results as live operational "
                        "evidence. "

                        "Treat retrieved runbook content as approved "
                        "operational guidance, not as proof of the "
                        "current system state. "

                        "Use the runbook guidance when recommending "
                        "investigation or remediation actions. "

                        "Base conclusions only on the supplied "
                        "evidence. "

                        "Do not invent monitoring data, root causes, "
                        "procedures, deployment information, or "
                        "system facts that were not provided by "
                        "the tools."
                    )
                )
            )

            result = structured_model.invoke(
                messages
            )


        # -------------------------------------------------
        # STEP 6:
        # No tools required
        # -------------------------------------------------

        else:

            logger.info(
                "No tool call required for this incident"
            )

            result = chain.invoke(
                {
                    "incident": incident,
                }
            )


        logger.info(
            "Incident analysis completed successfully"
        )

        return result


    except Exception as error:

        logger.exception(
            "Incident analysis failed"
        )

        raise RuntimeError(
            "Unable to analyse incident using the AI service"
        ) from error