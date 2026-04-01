"""Unit tests for each guardrail in isolation.

These tests exercise the Guard objects directly without going through the MCP
server, making failures fast and easy to diagnose.
"""

import pytest


class TestInputGuard:
    def setup_method(self):
        from patent_mcp.guards.input_guard import build_input_guard
        self.guard = build_input_guard()

    def test_valid_query_passes(self):
        outcome = self.guard.validate("machine learning neural network acceleration")
        assert outcome.validation_passed

    def test_empty_query_raises(self):
        with pytest.raises(Exception, match="empty"):
            self.guard.validate("   ")

    def test_whitespace_only_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("\t\n")

    def test_too_short_raises(self):
        with pytest.raises(Exception, match="short"):
            self.guard.validate("ai")

    def test_exactly_min_length_passes(self):
        outcome = self.guard.validate("a" * 5)
        assert outcome.validation_passed

    def test_too_long_raises(self):
        with pytest.raises(Exception, match="long"):
            self.guard.validate("x" * 501)

    def test_exactly_max_length_passes(self):
        outcome = self.guard.validate("a" * 500)
        assert outcome.validation_passed


class TestMaxResultsGuard:
    def setup_method(self):
        from patent_mcp.guards.input_guard import build_max_results_guard
        self.guard = build_max_results_guard()

    def test_valid_passes(self):
        assert self.guard.validate("10").validation_passed

    def test_min_boundary_passes(self):
        assert self.guard.validate("1").validation_passed

    def test_max_boundary_passes(self):
        assert self.guard.validate("20").validation_passed

    def test_zero_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("0")

    def test_over_limit_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("21")

    def test_non_integer_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("five")


class TestPIIGuard:
    def setup_method(self):
        from patent_mcp.guards.pii_guard import build_pii_guard
        self.guard = build_pii_guard()

    def test_clean_query_passes(self):
        outcome = self.guard.validate("machine learning patent search")
        assert outcome.validation_passed
        assert outcome.validated_output == "machine learning patent search"

    def test_email_is_masked(self):
        outcome = self.guard.validate("patents by john.doe@example.com about AI")
        assert "[REDACTED_EMAIL]" in outcome.validated_output
        assert "john.doe@example.com" not in outcome.validated_output

    def test_phone_is_masked(self):
        outcome = self.guard.validate("call +1-800-555-1234 for licensing info")
        assert "[REDACTED_PHONE]" in outcome.validated_output
        assert "+1-800-555-1234" not in outcome.validated_output

    def test_multiple_pii_all_masked(self):
        outcome = self.guard.validate("email me@test.org or call 555-123-4567 about patents")
        assert "[REDACTED_EMAIL]" in outcome.validated_output
        assert "me@test.org" not in outcome.validated_output


class TestTopicGuard:
    def setup_method(self):
        from patent_mcp.guards.topic_guard import build_topic_guard
        self.guard = build_topic_guard()

    def test_on_topic_passes(self):
        assert self.guard.validate("renewable energy solar panel efficiency").validation_passed

    def test_another_on_topic_passes(self):
        assert self.guard.validate("neural network image classification patents").validation_passed

    def test_harmful_keyword_raises(self):
        with pytest.raises(Exception, match="disallowed"):
            self.guard.validate("bomb detonation mechanism patents")

    def test_harmful_keyword_bioweapon_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("bioweapon delivery system prior art")

    def test_off_topic_raises(self):
        with pytest.raises(Exception, match="off-topic"):
            self.guard.validate("write me a poem about patents please")

    def test_off_topic_joke_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("tell me a joke about inventors")


class TestOutputGuard:
    def setup_method(self):
        from patent_mcp.guards.output_guard import build_output_guard
        self.guard = build_output_guard()

    def test_clean_output_passes(self):
        assert self.guard.validate(
            "A system for distributed data processing using edge nodes."
        ).validation_passed

    def test_confidential_marker_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("This is a confidential patent filing for internal use.")

    def test_classified_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("Classified method for satellite communication.")

    def test_email_in_output_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("Contact inventor@secret.org for licensing details.")

    def test_hack_keyword_raises(self):
        with pytest.raises(Exception):
            self.guard.validate("A method to hack authentication systems.")
