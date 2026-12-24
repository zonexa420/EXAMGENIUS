"""Shared constructors for validated syllabus-mapped question-bank records."""

from typing import Any


def _mcq(
    question: str,
    options: tuple[str, str, str, str],
    correct: str,
    explanation: str,
    difficulty: str = "Medium",
    important: bool = False,
) -> dict[str, Any]:
    return {
        "question": question,
        "options": list(options),
        "correct": correct,
        "explanation": explanation,
        "difficulty": difficulty,
        "is_important": important,
    }


def _short(
    question: str,
    answer: str,
    difficulty: str = "Easy",
    important: bool = False,
) -> dict[str, Any]:
    return {
        "question": question,
        "answer": answer,
        "difficulty": difficulty,
        "is_important": important,
    }


def _long(
    question: str,
    marks: int,
    answer: str,
    difficulty: str = "Medium",
    important: bool = False,
) -> dict[str, Any]:
    return {
        "question": question,
        "marks": marks,
        "answer": answer,
        "difficulty": difficulty,
        "is_important": important,
    }
