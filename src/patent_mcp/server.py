"""Patent MCP server.

Exposes the `search_patents` tool via FastMCP (stdio transport).
All input passes through a 4-stage guardrail pipeline before reaching the
stub search, and all output is filtered before returning to the client.

Guardrail pipeline (input side):
  [1] query length + empty check   → raises on failure
  [2] max_results range check       → raises on failure
  [3] PII masking                   → fixes value (never raises)
  [4] topic / content moderation    → raises on failure

Guardrail pipeline (output side):
  [5] per-result content filter     → drops offending result, logs warning

On any GuardrailViolation the tool returns a JSON error object instead of
propagating an exception to the MCP client.
"""

import json
import logging

from mcp.server.fastmcp import FastMCP

from patent_mcp.exceptions import GuardrailViolation
from patent_mcp.guards import (
    build_input_guard,
    build_max_results_guard,
    build_output_guard,
    build_pii_guard,
    build_topic_guard,
)
from patent_mcp.stubs import generate_stub_results

logger = logging.getLogger(__name__)

mcp = FastMCP(
    name="PatentSearchMCP",
    instructions=(
        "Search a patent database. "
        "Queries must be 5-500 characters, patent-domain relevant, and free of PII. "
        "max_results must be an integer between 1 and 20."
    ),
)

# Guards are stateless after construction — build once and reuse.
_input_guard = build_input_guard()
_max_results_guard = build_max_results_guard()
_pii_guard = build_pii_guard()
_topic_guard = build_topic_guard()
_output_guard = build_output_guard()


def _run_input_guardrails(query: str, max_results: int) -> str:
    """Apply all input-side guardrails in sequence.

    Returns the (possibly PII-masked) query string.
    Raises GuardrailViolation on any structural or moderation failure.
    """
    # [1] Query length / empty check
    try:
        _input_guard.validate(query)
    except Exception as exc:
        raise GuardrailViolation("input-validation", str(exc)) from exc

    # [2] max_results range
    try:
        _max_results_guard.validate(str(max_results))
    except Exception as exc:
        raise GuardrailViolation("input-validation", str(exc)) from exc

    # [3] PII masking — FIX action, never raises; returns masked value
    pii_outcome = _pii_guard.validate(query)
    clean_query: str = pii_outcome.validated_output if pii_outcome.validated_output is not None else query

    # [4] Topic / content moderation
    try:
        _topic_guard.validate(clean_query)
    except Exception as exc:
        raise GuardrailViolation("topic-moderation", str(exc)) from exc

    return clean_query


def _run_output_guardrails(results: list[dict]) -> list[dict]:
    """Apply output-side guardrails to each patent result.

    Results that fail the content filter are silently dropped (logged at
    WARNING). The server never raises on output failures — it degrades
    gracefully by returning fewer results.
    """
    safe: list[dict] = []
    for patent in results:
        combined = f"{patent.get('title', '')} {patent.get('abstract', '')}"
        try:
            _output_guard.validate(combined)
            safe.append(patent)
        except Exception as exc:
            logger.warning(
                "Dropping patent %s due to output guardrail: %s",
                patent.get("patent_id", "?"),
                exc,
            )
    return safe


@mcp.tool(
    name="search_patents",
    description=(
        "Search the patent database with a natural language query. "
        "Returns up to max_results matching patents as a JSON object. "
        "query: 5-500 characters, patent-domain relevant, no PII. "
        "max_results: integer 1-20 (default 5)."
    ),
)
def search_patents(query: str, max_results: int = 5) -> str:
    """MCP tool: search the stub patent database with full guardrail coverage.

    Returns a JSON string with one of two shapes:
      Success: {"query_received": str, "query_used": str, "result_count": int, "results": [...]}
      Failure: {"error": str, "guardrail": str}
    """
    try:
        clean_query = _run_input_guardrails(query, max_results)
    except GuardrailViolation as exc:
        return json.dumps({"error": exc.reason, "guardrail": exc.guardrail})

    raw_results = generate_stub_results(clean_query, max_results)
    safe_results = _run_output_guardrails(raw_results)

    return json.dumps(
        {
            "query_received": query,
            "query_used": clean_query,
            "result_count": len(safe_results),
            "results": safe_results,
        },
        indent=2,
    )


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
