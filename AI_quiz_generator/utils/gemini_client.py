"""Gemini API client using the official Google GenAI Python SDK."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from utils.prompt_template import QUIZ_SYSTEM_PROMPT, build_quiz_user_prompt
from utils.quiz_utils import QuizValidationError, parse_and_validate_quiz

# Default currently supported free-tier Gemini model (can be overridden via .env).
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"

# Load environment variables from the project root .env file.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)


class GeminiQuizError(Exception):
    """User-friendly error raised when quiz generation fails."""


def get_api_key() -> str:
    """Read GEMINI_API_KEY from environment variables without exposing it."""
    load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key or api_key == "your_gemini_api_key_here":
        raise GeminiQuizError(
            "Missing Gemini API key. Please add your `GEMINI_API_KEY` to the `.env` file "
            "and restart or retry. You can get a free key from Google AI Studio."
        )
    return api_key


def get_model_name() -> str:
    """Read the configured Gemini model name or fall back to the default model."""
    return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL


def _build_friendly_api_error(exc: Exception) -> GeminiQuizError:
    """Convert raw SDK or network exceptions into clear, beginner-friendly messages."""
    error_text = str(exc).lower()

    # Check common API error categories without leaking secrets.
    if (
        "api key" in error_text
        or "api_key_invalid" in error_text
        or "unauthenticated" in error_text
        or "401" in error_text
        or "403" in error_text
    ):
        return GeminiQuizError(
            "Invalid or unauthorized Gemini API key. Please verify `GEMINI_API_KEY` in your `.env` file."
        )

    if (
        "quota" in error_text
        or "resource_exhausted" in error_text
        or "rate limit" in error_text
        or "429" in error_text
    ):
        return GeminiQuizError(
            "API quota exceeded or rate limit reached. Please wait a moment and try again, "
            "or check your Google AI Studio quota."
        )

    if (
        "connection" in error_text
        or "timeout" in error_text
        or "network" in error_text
        or "name resolution" in error_text
        or "getaddrinfo" in error_text
    ):
        return GeminiQuizError(
            "Unable to connect to the Gemini API. Please check your internet connection and try again."
        )

    if "not found" in error_text or "404" in error_text:
        return GeminiQuizError(
            f"The configured Gemini model (`{get_model_name()}`) was not found or is not available "
            "for your API key. Update `GEMINI_MODEL` in your `.env` file."
        )

    return GeminiQuizError(
        "An unexpected error occurred while communicating with the Gemini API. Please try again."
    )


def generate_quiz(topic: str, difficulty: str, num_questions: int) -> dict[str, Any]:
    """Generate and validate a structured MCQ quiz using Gemini.

    Args:
        topic: Topic entered by the user.
        difficulty: Selected difficulty ("Beginner", "Intermediate", "Advanced").
        num_questions: Number of questions to generate (5, 10, or 15).

    Returns:
        Validated quiz dictionary containing `topic` and `questions`.

    Raises:
        GeminiQuizError: If input is invalid, API key is missing, network/API fails,
            or the returned JSON fails validation.
    """
    cleaned_topic = topic.strip()
    if not cleaned_topic:
        raise GeminiQuizError("Please enter a topic before generating a quiz.")

    api_key = get_api_key()
    model_name = get_model_name()
    user_prompt = build_quiz_user_prompt(cleaned_topic, difficulty, num_questions)

    try:
        # Initialize the official Google GenAI SDK client.
        client = genai.Client(api_key=api_key)

        # Request structured JSON output with a dedicated system prompt.
        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=QUIZ_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.7,
            ),
        )
    except genai_errors.APIError as exc:
        raise _build_friendly_api_error(exc) from exc
    except (OSError, ConnectionError, TimeoutError) as exc:
        raise GeminiQuizError(
            "Unable to connect to the Gemini API. Please check your internet connection and try again."
        ) from exc
    except Exception as exc:
        raise _build_friendly_api_error(exc) from exc

    raw_text = getattr(response, "text", None) or ""

    try:
        return parse_and_validate_quiz(
            raw_text=raw_text,
            expected_topic=cleaned_topic,
            expected_count=num_questions,
        )
    except QuizValidationError as exc:
        raise GeminiQuizError(str(exc)) from exc
