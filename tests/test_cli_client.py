"""
Unit tests for the CLI client module.

Tests command building, subprocess execution, and error handling.
Uses mocking to avoid actual CLI invocations during testing.
"""

from unittest.mock import MagicMock, patch

import pytest

from claude_invoker.cli_client import ClaudeCLIClient
from claude_invoker.config import Settings
from claude_invoker.exceptions import CLIClientError


class TestClaudeCLIClientCommandBuilding:
    """Tests for CLI command construction."""

    def test_build_command_basic_prompt(self) -> None:
        """Verify basic command includes --print and -p flags."""
        settings = Settings(anthropic_api_key="test-key", claude_cli_path="claude")
        client = ClaudeCLIClient(settings=settings)

        # Access the private method for testing command construction
        command = client._build_command("Hello", "", "text")

        # Verify the command structure
        assert command[0] == "claude"
        assert "--print" in command
        assert "-p" in command
        assert "Hello" in command

    def test_build_command_with_system_prompt(self) -> None:
        """Verify system prompt is included when provided."""
        settings = Settings(anthropic_api_key="test-key", claude_cli_path="claude")
        client = ClaudeCLIClient(settings=settings)

        command = client._build_command("Hello", "Be concise", "text")

        # System prompt should be passed via the --system-prompt flag
        assert "--system-prompt" in command
        assert "Be concise" in command

    def test_build_command_with_json_output(self) -> None:
        """Verify JSON output format flag is added when requested."""
        settings = Settings(anthropic_api_key="test-key", claude_cli_path="claude")
        client = ClaudeCLIClient(settings=settings)

        command = client._build_command("Hello", "", "json")

        # JSON format should include the --output-format flag
        assert "--output-format" in command
        assert "json" in command


class TestClaudeCLIClientExecution:
    """Tests for CLI subprocess execution."""

    @patch("claude_invoker.cli_client.subprocess.run")
    def test_successful_execution_returns_cli_response(self, mock_run: MagicMock) -> None:
        """Verify successful CLI execution produces a valid CLIResponse."""
        # Mock a successful subprocess result
        mock_run.return_value = MagicMock(
            stdout="Hello from Claude!\n",
            stderr="",
            returncode=0,
        )

        settings = Settings(anthropic_api_key="test-key")
        client = ClaudeCLIClient(settings=settings)
        response = client.send_prompt("Hello")

        # Verify the response fields
        assert response.text == "Hello from Claude!"
        assert response.exit_code == 0
        assert response.is_error is False

    @patch("claude_invoker.cli_client.subprocess.run")
    def test_failed_execution_marks_response_as_error(self, mock_run: MagicMock) -> None:
        """Verify non-zero exit code is reflected in CLIResponse."""
        # Mock a failed subprocess result
        mock_run.return_value = MagicMock(
            stdout="Error occurred\n",
            stderr="Some error details\n",
            returncode=1,
        )

        settings = Settings(anthropic_api_key="test-key")
        client = ClaudeCLIClient(settings=settings)
        response = client.send_prompt("Hello")

        # Verify error indicators are set
        assert response.exit_code == 1
        assert response.is_error is True

    @patch("claude_invoker.cli_client.subprocess.run")
    def test_file_not_found_raises_cli_client_error(self, mock_run: MagicMock) -> None:
        """Verify FileNotFoundError is wrapped in CLIClientError."""
        # Mock the subprocess raising FileNotFoundError
        mock_run.side_effect = FileNotFoundError("No such file")

        settings = Settings(anthropic_api_key="test-key")
        client = ClaudeCLIClient(settings=settings)

        with pytest.raises(CLIClientError, match="not found"):
            client.send_prompt("Hello")

    @patch("claude_invoker.cli_client.subprocess.run")
    def test_timeout_raises_cli_client_error(self, mock_run: MagicMock) -> None:
        """Verify subprocess timeout is wrapped in CLIClientError."""
        import subprocess

        # Mock a timeout during execution
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="claude", timeout=300)

        settings = Settings(anthropic_api_key="test-key")
        client = ClaudeCLIClient(settings=settings)

        with pytest.raises(CLIClientError, match="timed out"):
            client.send_prompt("Hello")


class TestClaudeCLIClientAvailability:
    """Tests for CLI availability checking."""

    @patch("claude_invoker.cli_client.subprocess.run")
    def test_check_cli_available_returns_true_when_found(self, mock_run: MagicMock) -> None:
        """Verify True is returned when CLI responds to --version."""
        mock_run.return_value = MagicMock(returncode=0)

        settings = Settings(anthropic_api_key="test-key")
        client = ClaudeCLIClient(settings=settings)

        assert client.check_cli_available() is True

    @patch("claude_invoker.cli_client.subprocess.run")
    def test_check_cli_available_returns_false_when_not_found(self, mock_run: MagicMock) -> None:
        """Verify False is returned when CLI is not on PATH."""
        mock_run.side_effect = FileNotFoundError()

        settings = Settings(anthropic_api_key="test-key")
        client = ClaudeCLIClient(settings=settings)

        assert client.check_cli_available() is False
