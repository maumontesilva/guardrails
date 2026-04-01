"""PII detection and masking guardrail.

Detects email addresses and phone numbers in query strings and replaces them
with [REDACTED_EMAIL] / [REDACTED_PHONE] placeholders. Uses OnFailAction.FIX
so the guard returns the cleaned string rather than raising an exception —
PII-containing queries are allowed through after masking.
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

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"\+?[\d][\d\s\-().]{7,}\d")


def _mask_pii(text: str) -> str:
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = _PHONE_RE.sub("[REDACTED_PHONE]", text)
    return text


@register_validator(name="patent/pii-masking", data_type="string")
class PIIMaskingValidator(Validator):
    """Detects PII and provides a masked fix_value.

    When on_fail=OnFailAction.FIX, the Guard returns the masked string as
    validated_output instead of raising. This is the correct pattern for
    redaction use cases where you want to sanitise rather than reject.
    """

    def validate(self, value: str, metadata: dict) -> ValidationResult:
        has_email = bool(_EMAIL_RE.search(value))
        has_phone = bool(_PHONE_RE.search(value))
        if has_email or has_phone:
            return FailResult(
                error_message="PII detected in query (email address or phone number).",
                fix_value=_mask_pii(value),
            )
        return PassResult()


def build_pii_guard() -> Guard:
    """Guard that masks PII and returns the cleaned value as validated_output."""
    return Guard().use(PIIMaskingValidator(on_fail=OnFailAction.FIX))
