from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import GEMINI_API_KEY, GEMINI_MODEL


model = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    api_key=GEMINI_API_KEY,
    temperature=0,
    max_retries=2,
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


output_parser = StrOutputParser()


chain = prompt | model | output_parser



def analyse_incident(incident: str) -> str:
    print("Calling Gemini...")

    result = chain.invoke(
        {
            "incident": incident
        }
    )

    print("Gemini response received.")

    return result