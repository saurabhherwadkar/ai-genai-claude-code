"""
Unit tests for the API client module.

Tests client initialization, error handling, and response parsing.
Uses mocking to avoid real API calls during testing.
"""

from unittest.mock import MagicMock, patch

import pytest

from claude_invoker.api_client import ClaudeAPIClient
from claude_invoker.config import Settings
from claude_invoker.exceptions import APIClientError, ConfigurationError


class TestClaudeAPIClientInitialization:
    """Tests for ClaudeAPIClient construction and validation."""

    def test_raises_configuration_error_when_api_key_missing(self) -> None:
        """Verify that missing API key raises ConfigurationError."""
        # Create settings with an empty API key
        settings = Settings(anthropic_api_key="")

        # Initialization should fail with a clear error message
        with pytest.raises(ConfigurationError, match="ANTHROPIC_API_KEY is not configured"):
            ClaudeAPIClient(settings=settings)

    @patch("claude_invoker.api_client.anthropic.Anthropic")
    def test_initializes_successfully_with_valid_key(self, mock_anthropic: MagicMock) -> None:
        """Verify that the client initializes when API key is present."""
        settings = Settings(anthropic_api_key="sk-ant-test-key-123")

        # Should not raise any exception
        ClaudeAPIClient(settings=settings)

        # Verify the Anthropic client was created with the correct key
        mock_anthropic.assert_called_once_with(api_key="sk-ant-test-key-123")


class TestClaudeAPIClientSendMessage:
    """Tests for the send_message method."""

    @patch("claude_invoker.api_client.anthropic.Anthropic")
    def test_send_message_returns_chat_response(self, mock_anthropic: MagicMock) -> None:
        """Verify that send_message returns a properly structured ChatResponse."""
        # Set up mock response from the Anthropic API
        mock_message = MagicMock()
        mock_message.content = [MagicMock(type="text", text="Hello!")]
        mock_message.model = "claude-sonnet-4-6"
        mock_message.stop_reason = "end_turn"
        mock_message.usage = MagicMock(
            input_tokens=10,
            output_tokens=5,
            cache_read_input_tokens=0,
            cache_creation_input_tokens=0,
        )

        # Configure the mock client to return our mock response
        mock_client_instance = mock_anthropic.return_value
        mock_client_instance.messages.create.return_value = mock_message

        # Create client and send a message
        settings = Settings(anthropic_api_key="sk-ant-test-key")
        client = ClaudeAPIClient(settings=settings)
        response = client.send_message("Hello")

        # Verify the response is correctly structured
        assert response.text == "Hello!"
        assert response.model == "claude-sonnet-4-6"
        assert response.stop_reason == "end_turn"
        assert response.usage.input_tokens == 10
        assert response.usage.output_tokens == 5

    @patch("claude_invoker.api_client.anthropic.Anthropic")
    def test_send_message_includes_system_prompt(self, mock_anthropic: MagicMock) -> None:
        """Verify that the system prompt is passed to the API when provided."""
        # Set up mock
        mock_message = MagicMock()
        mock_message.content = [MagicMock(type="text", text="Response")]
        mock_message.model = "claude-sonnet-4-6"
        mock_message.stop_reason = "end_turn"
        mock_message.usage = MagicMock(
            input_tokens=20,
            output_tokens=10,
            cache_read_input_tokens=0,
            cache_creation_input_tokens=0,
        )
        mock_client_instance = mock_anthropic.return_value
        mock_client_instance.messages.create.return_value = mock_message

        # Send message with system prompt
        settings = Settings(anthropic_api_key="sk-ant-test-key")
        client = ClaudeAPIClient(settings=settings)
        client.send_message("Hello", system_prompt="Be concise")

        # Verify the system prompt was included in the API call
        call_kwargs = mock_client_instance.messages.create.call_args[1]
        assert call_kwargs["system"] == "Be concise"


class TestClaudeAPIClientErrorHandling:
    """Tests for error handling in the API client."""

    @patch("claude_invoker.api_client.anthropic.Anthropic")
    def test_authentication_error_raises_api_client_error(self, mock_anthropic: MagicMock) -> None:
        """Verify that authentication failures are wrapped in APIClientError."""
        import anthropic

        # Configure the mock to raise an authentication error
        mock_client_instance = mock_anthropic.return_value
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.json.return_value = {"error": {"message": "Invalid API key"}}
        mock_client_instance.messages.create.side_effect = anthropic.AuthenticationError(
            message="Invalid API key",
            response=mock_response,
            body={"error": {"message": "Invalid API key"}},
        )

        # The error should be caught and re-raised as APIClientError
        settings = Settings(anthropic_api_key="sk-ant-invalid-key")
        client = ClaudeAPIClient(settings=settings)
        with pytest.raises(APIClientError, match="Authentication failed"):
            client.send_message("Hello")
