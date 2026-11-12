from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import GEMINI_API_KEY, GEMINI_MODEL
from src.models import IncidentAnalysis
import logging

logger = logging.getLogger(__name__)

model = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    api_key=GEMINI_API_KEY,
    max_retries=2,
)

structured_model = model.with_structured_output(
    IncidentAnalysis,
    method="json_schema",
)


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
""",
        ),
        (
            "human",
            "Incident:\n{incident}",
        ),
    ]
)


chain = prompt | structured_model


def analyse_incident(incident: str) -> IncidentAnalysis:
    logger.info("Starting incident analysis")

    try:
        result = chain.invoke(
            {
                "incident": incident,
            }
        )

        logger.info("Incident analysis completed successfully")

        return result

    except Exception as error:
        logger.exception("Incident analysis failed")
        raise RuntimeError(
            "Unable to analyse incident using the AI service"
        ) from error