"""Helpers for parsing, validating, and scoring generated quiz data."""

from __future__ import annotations

import json
import re
from typing import Any

VALID_OPTIONS = ("A", "B", "C", "D")


class QuizValidationError(ValueError):
    """Raised when the generated quiz JSON does not match the expected structure."""


def extract_json_text(raw_text: str) -> str:
    """Extract raw JSON text from an LLM response.

    Handles occasional markdown code fences (```json ... ```) gracefully.
    """
    if not raw_text or not raw_text.strip():
        raise QuizValidationError("The AI model returned an empty response. Please try again.")

    text = raw_text.strip()

    # Remove markdown code fences if the model wrapped the JSON in them.
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()

    # Fallback: slice from first '{' to last '}' if extra prose slipped in.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]

    return text


def parse_and_validate_quiz(
    raw_text: str,
    expected_topic: str,
    expected_count: int,
) -> dict[str, Any]:
    """Parse raw JSON text and validate every quiz field and constraint.

    Validates:
    - JSON syntax is valid.
    - Top-level object contains a non-empty `questions` list.
    - Each question has non-empty `question`, `options` (A/B/C/D), `correct_answer`, `explanation`.
    - No duplicate questions exist.
    - The total number of valid unique questions matches `expected_count`.

    Returns:
        A clean, normalized quiz dictionary.
    """
    json_text = extract_json_text(raw_text)

    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise QuizValidationError(
            "The AI model returned invalid JSON that could not be parsed. Please try again."
        ) from exc

    if not isinstance(data, dict):
        raise QuizValidationError("Invalid quiz format: expected a JSON object at the top level.")

    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or not raw_questions:
        raise QuizValidationError("Invalid quiz format: 'questions' list is missing or empty.")

    validated_questions: list[dict[str, Any]] = []
    seen_questions: set[str] = set()

    for idx, item in enumerate(raw_questions, start=1):
        if not isinstance(item, dict):
            raise QuizValidationError(f"Question {idx} is not a valid object.")

        question_text = str(item.get("question", "")).strip()
        if not question_text:
            raise QuizValidationError(f"Question {idx} is missing question text.")

        # Detect duplicate questions (case-insensitive, collapsed whitespace).
        normalized_q = " ".join(question_text.lower().split())
        if normalized_q in seen_questions:
            raise QuizValidationError(
                f"Duplicate question detected (Question {idx}). Please regenerate the quiz."
            )
        seen_questions.add(normalized_q)

        options = item.get("options")
        if not isinstance(options, dict):
            raise QuizValidationError(f"Question {idx} is missing the 'options' dictionary.")

        cleaned_options: dict[str, str] = {}
        for key in VALID_OPTIONS:
            val = options.get(key)
            if val is None or not str(val).strip():
                raise QuizValidationError(f"Question {idx} is missing option '{key}'.")
            cleaned_options[key] = str(val).strip()

        correct_answer = str(item.get("correct_answer", "")).strip().upper()
        if correct_answer not in VALID_OPTIONS:
            raise QuizValidationError(
                f"Question {idx} has an invalid 'correct_answer' ({correct_answer!r}). "
                f"Expected one of A, B, C, or D."
            )

        explanation = str(item.get("explanation", "")).strip()
        if not explanation:
            raise QuizValidationError(f"Question {idx} is missing an explanation.")

        validated_questions.append(
            {
                "question": question_text,
                "options": cleaned_options,
                "correct_answer": correct_answer,
                "explanation": explanation,
            }
        )

    if len(validated_questions) != expected_count:
        raise QuizValidationError(
            f"Expected {expected_count} questions, but received {len(validated_questions)}. "
            "Please try generating the quiz again."
        )

    topic = str(data.get("topic", "")).strip() or expected_topic.strip()

    return {
        "topic": topic,
        "questions": validated_questions,
    }


def get_performance_message(percentage: float) -> str:
    """Return an encouraging performance message based on percentage score."""
    if percentage >= 90:
        return "Outstanding! You have mastered this topic."
    if percentage >= 75:
        return "Excellent! Great understanding of the topic."
    if percentage >= 60:
        return "Good job! A little more practice will make it perfect."
    if percentage >= 40:
        return "Fair attempt! Review the explanations and try again."
    return "Keep learning! Go through the explanations below and retake the quiz."


def calculate_quiz_results(
    questions: list[dict[str, Any]],
    user_answers: dict[int, str | None],
) -> dict[str, Any]:
    """Compare user answers with correct answers and calculate score metrics.

    Formula:
        Percentage = (Correct Answers / Total Questions) * 100

    Args:
        questions: Validated list of question dictionaries.
        user_answers: Mapping of question index (0-based) to selected option key or None.

    Returns:
        Dictionary containing score summary and per-question review details.
    """
    total_questions = len(questions)
    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0
    details: list[dict[str, Any]] = []

    for idx, question in enumerate(questions):
        selected = user_answers.get(idx)
        correct = question["correct_answer"]

        if selected is None or selected not in VALID_OPTIONS:
            status = "unanswered"
            unanswered_count += 1
        elif selected == correct:
            status = "correct"
            correct_count += 1
        else:
            status = "incorrect"
            incorrect_count += 1

        details.append(
            {
                "number": idx + 1,
                "question": question["question"],
                "options": question["options"],
                "user_answer": selected,
                "correct_answer": correct,
                "explanation": question["explanation"],
                "status": status,
            }
        )

    percentage = (correct_count / total_questions) * 100 if total_questions > 0 else 0.0

    return {
        "total_questions": total_questions,
        "correct_answers": correct_count,
        "incorrect_answers": incorrect_count,
        "unanswered_questions": unanswered_count,
        "percentage": round(percentage, 2),
        "performance_message": get_performance_message(percentage),
        "details": details,
    }
