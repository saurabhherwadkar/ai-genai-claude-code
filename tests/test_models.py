"""
Unit tests for the data models module.

Tests Pydantic model creation, defaults, and serialization behavior.
"""


from claude_invoker.models import ChatResponse, CLIResponse, TokenUsage, ToolCall, ToolResult


class TestTokenUsage:
    """Tests for the TokenUsage model."""

    def test_default_values_are_zero(self) -> None:
        """Verify all token counts default to zero."""
        usage = TokenUsage()

        assert usage.input_tokens == 0
        assert usage.output_tokens == 0
        assert usage.cache_read_input_tokens == 0
        assert usage.cache_creation_input_tokens == 0

    def test_custom_values_are_stored(self) -> None:
        """Verify that provided values override defaults."""
        usage = TokenUsage(input_tokens=100, output_tokens=50)

        assert usage.input_tokens == 100
        assert usage.output_tokens == 50


class TestChatResponse:
    """Tests for the ChatResponse model."""

    def test_default_values(self) -> None:
        """Verify default values for an empty response."""
        response = ChatResponse()

        assert response.text == ""
        assert response.model == ""
        assert response.stop_reason == ""
        assert response.usage.input_tokens == 0

    def test_full_response_construction(self) -> None:
        """Verify a fully populated response stores all fields correctly."""
        usage = TokenUsage(input_tokens=150, output_tokens=75)
        response = ChatResponse(
            text="Hello, world!",
            model="claude-sonnet-4-6",
            stop_reason="end_turn",
            usage=usage,
        )

        assert response.text == "Hello, world!"
        assert response.model == "claude-sonnet-4-6"
        assert response.stop_reason == "end_turn"
        assert response.usage.input_tokens == 150


class TestToolCall:
    """Tests for the ToolCall model."""

    def test_tool_call_creation(self) -> None:
        """Verify that a tool call stores name and input data."""
        tool_call = ToolCall(
            tool_use_id="toolu_123",
            name="calculator",
            input_data={"operation": "add", "operand_a": 2, "operand_b": 3},
        )

        assert tool_call.tool_use_id == "toolu_123"
        assert tool_call.name == "calculator"
        assert tool_call.input_data["operation"] == "add"


class TestToolResult:
    """Tests for the ToolResult model."""

    def test_successful_result(self) -> None:
        """Verify a successful tool result is not marked as error."""
        result = ToolResult(
            tool_use_id="toolu_123",
            content="2 + 3 = 5",
            is_error=False,
        )

        assert result.content == "2 + 3 = 5"
        assert result.is_error is False

    def test_error_result(self) -> None:
        """Verify an error tool result has is_error set to True."""
        result = ToolResult(
            tool_use_id="toolu_456",
            content="Division by zero",
            is_error=True,
        )

        assert result.is_error is True


class TestCLIResponse:
    """Tests for the CLIResponse model."""

    def test_successful_cli_response(self) -> None:
        """Verify a successful CLI response has exit_code 0 and is_error False."""
        response = CLIResponse(
            text="Hello from CLI",
            exit_code=0,
            is_error=False,
            raw_output="Hello from CLI\n",
        )

        assert response.text == "Hello from CLI"
        assert response.exit_code == 0
        assert response.is_error is False

    def test_error_cli_response(self) -> None:
        """Verify a failed CLI response has non-zero exit code and is_error True."""
        response = CLIResponse(
            text="Command not found",
            exit_code=1,
            is_error=True,
            raw_output="Command not found\n",
        )

        assert response.exit_code == 1
        assert response.is_error is True
