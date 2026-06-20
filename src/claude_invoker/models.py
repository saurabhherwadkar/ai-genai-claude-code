"""
Data models for Claude Invoker responses and requests.

Defines Pydantic models that provide typed, validated representations
of API responses, tool call results, and CLI output.
"""

from pydantic import BaseModel, Field


class TokenUsage(BaseModel):
    """
    Represents token usage statistics from a Claude API response.

    Attributes:
        input_tokens: Number of tokens in the input prompt.
        output_tokens: Number of tokens in the generated response.
        cache_read_input_tokens: Number of tokens served from the prompt cache.
        cache_creation_input_tokens: Number of tokens written to the prompt cache.
    """

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0


class ChatResponse(BaseModel):
    """
    Represents a structured response from a Claude chat interaction.

    Attributes:
        text: The text content of Claude's response.
        model: The model identifier that generated the response.
        stop_reason: The reason the model stopped generating (e.g., 'end_turn', 'tool_use').
        usage: Token usage statistics for the request.
    """

    text: str = ""
    model: str = ""
    stop_reason: str = ""
    usage: TokenUsage = Field(default_factory=TokenUsage)


class ToolCall(BaseModel):
    """
    Represents a tool call request from Claude.

    Attributes:
        tool_use_id: Unique identifier for this tool invocation.
        name: The name of the tool Claude wants to call.
        input_data: The input parameters for the tool as a dictionary.
    """

    tool_use_id: str = ""
    name: str = ""
    input_data: dict = Field(default_factory=dict)


class ToolResult(BaseModel):
    """
    Represents the result of executing a tool.

    Attributes:
        tool_use_id: The identifier of the tool call this result corresponds to.
        content: The string content returned by the tool execution.
        is_error: Whether the tool execution resulted in an error.
    """

    tool_use_id: str = ""
    content: str = ""
    is_error: bool = False


class CLIResponse(BaseModel):
    """
    Represents the parsed output from a Claude Code CLI invocation.

    Attributes:
        text: The text output from the CLI command.
        exit_code: The process exit code (0 indicates success).
        is_error: Whether the CLI execution resulted in an error.
        raw_output: The complete unprocessed stdout from the CLI process.
    """

    text: str = ""
    exit_code: int = 0
    is_error: bool = False
    raw_output: str = ""
