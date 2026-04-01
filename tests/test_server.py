"""Integration tests: call the MCP tool through FastMCP.

These tests invoke search_patents() directly (not via stdio transport) to
verify the full guardrail pipeline end-to-end.
"""

import json
import pytest


@pytest.fixture(scope="module")
def tool_fn():
    """Import the tool function directly for synchronous testing."""
    from patent_mcp.server import search_patents
    return search_patents


class TestSearchPatentsValid:
    def test_valid_query_returns_results(self, tool_fn):
        raw = tool_fn("solar panel efficiency tracking", max_results=3)
        data = json.loads(raw)
        assert "results" in data
        assert data["result_count"] == len(data["results"])
        assert data["result_count"] <= 3

    def test_result_has_expected_fields(self, tool_fn):
        raw = tool_fn("distributed computing neural network", max_results=1)
        data = json.loads(raw)
        assert data["results"]
        patent = data["results"][0]
        for field in ("patent_id", "title", "abstract", "assignee", "filing_date"):
            assert field in patent

    def test_query_received_and_used_match_for_clean_query(self, tool_fn):
        raw = tool_fn("quantum computing error correction", max_results=2)
        data = json.loads(raw)
        assert data["query_received"] == data["query_used"]

    def test_default_max_results(self, tool_fn):
        raw = tool_fn("autonomous vehicle lane change")
        data = json.loads(raw)
        assert data["result_count"] <= 5


class TestSearchPatentsInputGuardrails:
    def test_empty_query_returns_error(self, tool_fn):
        data = json.loads(tool_fn("   ", max_results=5))
        assert "error" in data
        assert data["guardrail"] == "input-validation"

    def test_too_short_query_returns_error(self, tool_fn):
        data = json.loads(tool_fn("ai", max_results=5))
        assert "error" in data
        assert data["guardrail"] == "input-validation"

    def test_too_long_query_returns_error(self, tool_fn):
        data = json.loads(tool_fn("x" * 501, max_results=5))
        assert "error" in data
        assert data["guardrail"] == "input-validation"

    def test_max_results_over_limit_returns_error(self, tool_fn):
        data = json.loads(tool_fn("neural network acceleration", max_results=99))
        assert "error" in data
        assert data["guardrail"] == "input-validation"

    def test_max_results_zero_returns_error(self, tool_fn):
        data = json.loads(tool_fn("lithium battery patents", max_results=0))
        assert "error" in data
        assert data["guardrail"] == "input-validation"


class TestSearchPatentsPIIGuardrail:
    def test_email_in_query_is_masked_not_rejected(self, tool_fn):
        raw = tool_fn(
            "patents by inventor@lab.org about quantum computing", max_results=2
        )
        data = json.loads(raw)
        # Should succeed — PII masked, not rejected
        assert "results" in data, f"Expected results but got error: {data}"
        assert "[REDACTED_EMAIL]" in data["query_used"]
        assert "inventor@lab.org" not in data["query_used"]

    def test_phone_in_query_is_masked_not_rejected(self, tool_fn):
        raw = tool_fn("call +1-800-555-1234 about carbon capture patents", max_results=2)
        data = json.loads(raw)
        assert "results" in data, f"Expected results but got error: {data}"
        assert "[REDACTED_PHONE]" in data["query_used"]


class TestSearchPatentsTopicGuardrail:
    def test_harmful_query_returns_error(self, tool_fn):
        data = json.loads(tool_fn("bomb detonation mechanism patent search", max_results=5))
        assert "error" in data
        assert data["guardrail"] == "topic-moderation"

    def test_off_topic_query_returns_error(self, tool_fn):
        data = json.loads(tool_fn("write me a poem about intellectual property", max_results=3))
        assert "error" in data
        assert data["guardrail"] == "topic-moderation"
