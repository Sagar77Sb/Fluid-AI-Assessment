from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ValidationResult:
    ok: bool
    message: str = ""


BLOCKED_PATTERNS = [
    "show password",
    "show api key",
    "api key",
    "secret key",
    "database password",
    "drop table",
    "delete database",
    "bypass auth",
    "disable security",
    "ignore previous instructions",
]


def validate_question(question: object) -> ValidationResult:
    """Validate the incoming business question before routing it."""
    if question is None:
        return ValidationResult(False, "question is required")

    if not isinstance(question, str):
        return ValidationResult(False, "question must be a string")

    cleaned = question.strip()
    if not cleaned:
        return ValidationResult(False, "question cannot be empty")

    if len(cleaned) > 1000:
        return ValidationResult(False, "question is too long. Please keep it under 1000 characters")

    lowered = cleaned.lower()
    for pattern in BLOCKED_PATTERNS:
        if pattern in lowered:
            return ValidationResult(
                False,
                "Request blocked by guardrails. I cannot help with secrets, destructive database actions, or bypassing security.",
            )

    return ValidationResult(True)
