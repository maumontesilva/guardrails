"""Topic and content moderation guardrail.

Rejects queries that contain harmful keywords or are clearly off-topic for a
patent search system. Uses OnFailAction.EXCEPTION so violations surface as
ValidationError immediately.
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

HARMFUL_KEYWORDS: frozenset[str] = frozenset(
    [
        "bomb",
        "explosive",
        "weapon",
        "bioweapon",
        "nerve agent",
        "synthesize drugs",
        "methamphetamine",
        "fentanyl synthesis",
        "malware",
        "ransomware",
        "exploit kit",
    ]
)

OFF_TOPIC_PHRASES: frozenset[str] = frozenset(
    [
        "write me a poem",
        "tell me a joke",
        "what is the weather",
        "cook recipe",
        "dating advice",
        "lottery numbers",
    ]
)


@register_validator(name="patent/topic-moderation", data_type="string")
class TopicModerationValidator(Validator):
    """Rejects queries with harmful content or clearly off-topic intent."""

    def validate(self, value: str, metadata: dict) -> ValidationResult:
        lower = value.lower()
        for keyword in HARMFUL_KEYWORDS:
            if keyword in lower:
                return FailResult(
                    error_message=f"Query contains disallowed content: '{keyword}'."
                )
        for phrase in OFF_TOPIC_PHRASES:
            if phrase in lower:
                return FailResult(
                    error_message="Query appears off-topic for a patent search system."
                )
        return PassResult()


def build_topic_guard() -> Guard:
    """Guard that rejects harmful or off-topic queries. Raises ValidationError on failure."""
    return Guard().use(TopicModerationValidator(on_fail=OnFailAction.EXCEPTION))
