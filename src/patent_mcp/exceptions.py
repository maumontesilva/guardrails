class GuardrailViolation(Exception):
    """Raised when a guardrail rejects input or output.

    Carries the guardrail name and human-readable reason so the MCP tool
    can surface it cleanly to the client instead of propagating an unhandled
    exception.
    """

    def __init__(self, guardrail: str, reason: str) -> None:
        super().__init__(reason)
        self.guardrail = guardrail
        self.reason = reason
