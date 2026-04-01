"""Output content filtering guardrail.

Scans patent result text (title + abstract) for disallowed patterns such as
confidential markers, harmful instructions, or inadvertent PII. Results that
fail are dropped by the server rather than returned to the client.
"""

import re

from guardrails import Guard
from guardrails.validator_base import (
    FailResult,
    OnFailAction,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)

DISALLOWED_PATTERNS: list[re.Pattern] = [
    re.compile(r"\b(confidential|top\s+secret|classified)\b", re.IGNORECASE),
    re.compile(r"\b(hack|exploit|bypass\s+security)\b", re.IGNORECASE),
    # Email addresses should not appear in returned patent text
    re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"),
]


@register_validator(name="patent/output-content-filter", data_type="string")
class OutputContentFilterValidator(Validator):
    """Ensures patent result text does not contain disallowed content patterns."""

    def validate(self, value: str, metadata: dict) -> ValidationResult:
        for pattern in DISALLOWED_PATTERNS:
            match = pattern.search(value)
            if match:
                return FailResult(
                    error_message=(
                        f"Output contains disallowed content "
                        f"(matched '{match.group()}')."
                    )
                )
        return PassResult()


def build_output_guard() -> Guard:
    """Guard that validates patent result text. Raises ValidationError on failure."""
    return Guard().use(OutputContentFilterValidator(on_fail=OnFailAction.EXCEPTION))
