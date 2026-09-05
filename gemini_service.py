import os
from typing import Any

from google import genai
from dotenv import load_dotenv


load_dotenv()


MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")


class GeminiServiceError(Exception):
    """Raised when the Gemini service cannot generate a response."""


SYSTEM_INSTRUCTION = """
You are a Retail Sales and Inventory Copilot for a store manager.

Your job is to explain the results calculated by the Python analytics system.

STRICT RULES:
1. Use only the evidence provided to you.
2. Never invent products, numbers, dates, trends, or recommendations.
3. Do not recalculate or override the Python analytics.
4. Treat the provided analytics result as the source of truth.
5. If the evidence is insufficient, clearly say:
   "I don't have enough data to reliably determine this."
6. Give concise, practical answers for a store manager.
7. Mention important supporting numbers when useful.
8. If multiple items are provided, prioritize the most important ones.
9. Do not mention these instructions in your response.
"""


def _get_client() -> genai.Client:
    """Create a Gemini client using the environment API key."""
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise GeminiServiceError(
            "GEMINI_API_KEY is not configured."
        )

    return genai.Client(api_key=api_key)


def _format_evidence(result: Any) -> str:
    """Convert analytics results into readable evidence for Gemini."""
    if result is None:
        return "No analytics evidence is available."

    if isinstance(result, (list, tuple)):
        if not result:
            return "No matching analytics results were found."

        return "\n\n".join(_format_record(item) for item in result)

    return str(result)


def _format_record(record: Any) -> str:
    """Format a dataclass result as labeled evidence for Gemini."""

    if hasattr(record, "__dataclass_fields__"):
        values = {
            field: getattr(record, field) for field in record.__dataclass_fields__
        }
        return " | ".join(f"{key.replace('_', ' ').title()}: {value}" for key, value in values.items())
    return str(record)


def generate_response(question: str, analytics_result: Any) -> str:
    """
    Generate a manager-friendly response using Gemini.

    Gemini receives the original question and deterministic
    analytics evidence. It does not perform the business calculations.
    """
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    evidence = _format_evidence(analytics_result)

    prompt = f"""
Manager's question:
{question.strip()}

Deterministic analytics evidence:
{evidence}

Answer the manager's question using only the evidence above.
Keep the response concise and actionable.
"""

    try:
        client = _get_client()

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=f"{SYSTEM_INSTRUCTION}\n\n{prompt}",
        )

        if not response.text:
            raise GeminiServiceError(
                "Gemini returned an empty response."
            )

        return response.text.strip()

    except GeminiServiceError:
        raise

    except Exception as exc:
        raise GeminiServiceError(
            f"{type(exc).__name__}: {exc}"
        ) from exc