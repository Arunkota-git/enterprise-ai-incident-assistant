import time

from google import genai
from google.genai.errors import ServerError

from src.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_FALLBACK_MODEL,
)


client = genai.Client(api_key=GEMINI_API_KEY)


def call_gemini(model: str, prompt: str) -> str:
    max_attempts = 3
    delay = 2

    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
            )

            return response.text

        except ServerError:
            if attempt == max_attempts - 1:
                raise

            time.sleep(delay)
            delay *= 2


def analyse_incident(incident: str) -> str:
    prompt = f"""
You are an enterprise IT incident triage assistant.

Analyse the following incident.

Return:
1. Short summary
2. Severity: Low, Medium, High, or Critical
3. Category
4. Recommended next action

Incident:
{incident}
"""

    try:
        return call_gemini(
            GEMINI_MODEL,
            prompt,
        )

    except ServerError:
        print(
            f"Primary model unavailable. "
            f"Switching to {GEMINI_FALLBACK_MODEL}."
        )

        return call_gemini(
            GEMINI_FALLBACK_MODEL,
            prompt,
        )