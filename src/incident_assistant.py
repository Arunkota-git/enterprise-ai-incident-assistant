from src.models import IncidentAnalysis
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import GEMINI_API_KEY, GEMINI_MODEL


model = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    api_key=GEMINI_API_KEY,
    temperature=0,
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

Analyse incidents accurately and concisely.

Return:
1. Short summary
2. Severity: Low, Medium, High, or Critical
3. Category
4. Recommended next action
""",
        ),
        (
            "human",
            """
Incident:

{incident}
""",
        ),
    ]
)


chain = prompt | structured_model



def analyse_incident(
    incident: str,
) -> IncidentAnalysis:

    return chain.invoke(
        {
            "incident": incident,
        }
    )