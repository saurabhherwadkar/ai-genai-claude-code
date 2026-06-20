"""
Custom exception classes for the Claude Invoker application.

Provides domain-specific exceptions that distinguish between
API errors, CLI errors, configuration issues, and tool failures.
"""


class ClaudeInvokerError(Exception):
    """
    Base exception for all Claude Invoker errors.

    All custom exceptions in this module inherit from this class,
    allowing callers to catch all invoker-related errors with a single handler.
    """

    pass


class APIClientError(ClaudeInvokerError):
    """
    Raised when an error occurs during Anthropic API communication.

    This covers network failures, authentication errors, rate limits,
    and unexpected API response formats.
    """

    pass


class CLIClientError(ClaudeInvokerError):
    """
    Raised when the Claude Code CLI subprocess fails.

    This covers cases where the CLI is not found, returns a non-zero
    exit code, or produces unparseable output.
    """

    pass


class ConfigurationError(ClaudeInvokerError):
    """
    Raised when required configuration is missing or invalid.

    This covers missing API keys, invalid model names,
    and malformed configuration values.
    """

    pass


class ToolExecutionError(ClaudeInvokerError):
    """
    Raised when a tool execution fails during an agentic loop.

    This covers cases where a registered tool raises an exception
    or returns an invalid result.
    """

    pass
