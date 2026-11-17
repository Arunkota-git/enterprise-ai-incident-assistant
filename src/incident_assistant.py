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
Do not invent monitoring information that was not returned by a tool.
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
# 7. Existing structured-output chain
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
        # Convert the prompt into LangChain messages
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

        # Temporary learning/debug output
        print(
            "TOOL CALLS:",
            ai_message.tool_calls,
        )


        # -------------------------------------------------
        # STEP 3:
        # Preserve Gemini's complete AIMessage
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
            # Ask Gemini to produce the final analysis
            # using the tool evidence
            # ---------------------------------------------

            messages.append(
                HumanMessage(
                    content=(
                        "Using the original incident description "
                        "and the tool results above, produce the "
                        "final incident analysis. "
                        "Use monitoring evidence where available. "
                        "Clearly base conclusions on returned data "
                        "and do not invent unavailable system facts."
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