"""
Unit tests for the configuration module.

Tests Settings loading, validation, and default value behavior.
"""

import logging

from claude_invoker.config import Settings


class TestSettings:
    """Tests for the Settings configuration class."""

    def test_default_model_is_sonnet(self) -> None:
        """Verify that the default model is claude-sonnet-4-6."""
        # Create settings without any environment overrides
        settings = Settings(anthropic_api_key="test-key")

        # Assert the default model matches the expected value
        assert settings.claude_model == "claude-sonnet-4-6"

    def test_default_max_tokens(self) -> None:
        """Verify that the default max_tokens is 16000."""
        settings = Settings(anthropic_api_key="test-key")

        assert settings.claude_max_tokens == 16000

    def test_default_log_level_is_info(self) -> None:
        """Verify that the default log level is INFO."""
        settings = Settings(anthropic_api_key="test-key")

        assert settings.log_level == "INFO"

    def test_get_log_level_returns_correct_constant(self) -> None:
        """Verify that get_log_level maps string levels to logging constants."""
        settings = Settings(anthropic_api_key="test-key", log_level="DEBUG")

        assert settings.get_log_level() == logging.DEBUG

    def test_get_log_level_handles_unknown_level(self) -> None:
        """Verify that an unknown log level falls back to INFO."""
        settings = Settings(anthropic_api_key="test-key", log_level="UNKNOWN")

        assert settings.get_log_level() == logging.INFO

    def test_validate_api_key_returns_true_when_set(self) -> None:
        """Verify validation passes when API key is configured."""
        settings = Settings(anthropic_api_key="sk-ant-test-key")

        assert settings.validate_api_key() is True

    def test_validate_api_key_returns_false_when_empty(self) -> None:
        """Verify validation fails when API key is empty."""
        settings = Settings(anthropic_api_key="")

        assert settings.validate_api_key() is False

    def test_default_cli_path(self) -> None:
        """Verify the default CLI path is 'claude'."""
        settings = Settings(anthropic_api_key="test-key")

        assert settings.claude_cli_path == "claude"
