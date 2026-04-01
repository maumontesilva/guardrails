"""Input validation guardrails.

Validates the query string (length, non-empty) and the max_results integer
(range 1-20). Uses OnFailAction.EXCEPTION so invalid input raises immediately.
"""

from guardrails import Guard
from guardrails.validator_base import (
    FailResult,
    OnFailAction,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)


@register_validator(name="patent/query-length", data_type="string")
class QueryLengthValidator(Validator):
    """Validates that a query is between min_length and max_length characters."""

    def __init__(
        self,
        min_length: int = 5,
        max_length: int = 500,
        on_fail: OnFailAction = OnFailAction.EXCEPTION,
    ) -> None:
        super().__init__(on_fail=on_fail, min_length=min_length, max_length=max_length)
        self.min_length = min_length
        self.max_length = max_length

    def validate(self, value: str, metadata: dict) -> ValidationResult:
        stripped = value.strip()
        if not stripped:
            return FailResult(error_message="Query must not be empty or whitespace-only.")
        if len(stripped) < self.min_length:
            return FailResult(
                error_message=(
                    f"Query too short: {len(stripped)} chars (minimum {self.min_length})."
                )
            )
        if len(stripped) > self.max_length:
            return FailResult(
                error_message=(
                    f"Query too long: {len(stripped)} chars (maximum {self.max_length})."
                )
            )
        return PassResult()


@register_validator(name="patent/max-results-range", data_type="string")
class MaxResultsValidator(Validator):
    """Validates that max_results (passed as a string) is an integer in [1, 20]."""

    def validate(self, value: str, metadata: dict) -> ValidationResult:
        try:
            n = int(value)
        except ValueError:
            return FailResult(
                error_message=f"max_results must be an integer, got: {value!r}."
            )
        if n < 1 or n > 20:
            return FailResult(
                error_message=f"max_results must be between 1 and 20, got {n}."
            )
        return PassResult()


def build_input_guard() -> Guard:
    """Guard that validates query length. Raises ValidationError on failure."""
    return Guard().use(QueryLengthValidator(on_fail=OnFailAction.EXCEPTION))


def build_max_results_guard() -> Guard:
    """Guard that validates the max_results range. Raises ValidationError on failure."""
    return Guard().use(MaxResultsValidator(on_fail=OnFailAction.EXCEPTION))
