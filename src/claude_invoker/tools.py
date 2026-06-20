"""
Tool definitions module for Claude's agentic tool-use capability.

Provides a registry of custom tools that Claude can invoke during
an agentic conversation loop, along with their schemas and handlers.
"""

import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from claude_invoker.exceptions import ToolExecutionError
from claude_invoker.logger import setup_logger

# Module-level logger for tool execution events
logger: logging.Logger = setup_logger(__name__)


class ToolRegistry:
    """
    Registry for custom tools that Claude can invoke.

    Maintains a mapping of tool names to their definitions (JSON schema)
    and handler functions, enabling dynamic tool registration and execution.

    Attributes:
        _tools: Dictionary mapping tool names to their schema definitions.
        _handlers: Dictionary mapping tool names to their callable handlers.
    """

    def __init__(self) -> None:
        """Initialize an empty tool registry."""
        self._tools: dict[str, dict[str, Any]] = {}
        self._handlers: dict[str, Callable] = {}

    def register(self, name: str, description: str, input_schema: dict[str, Any], handler: Callable) -> None:
        """
        Register a new tool with its schema and handler function.

        Args:
            name: Unique identifier for the tool.
            description: Human-readable description of what the tool does.
            input_schema: JSON Schema defining the tool's expected input parameters.
            handler: Callable that executes the tool logic and returns a string result.
        """
        # Store the tool definition in the format expected by the Anthropic API
        self._tools[name] = {
            "name": name,
            "description": description,
            "input_schema": input_schema,
        }
        # Store the handler function for execution
        self._handlers[name] = handler
        logger.info("Registered tool: %s", name)

    def get_tool_definitions(self) -> list[dict[str, Any]]:
        """
        Get all registered tool definitions for the API request.

        Returns:
            list: A list of tool definition dictionaries ready for the tools parameter.
        """
        return list(self._tools.values())

    def execute(self, name: str, input_data: dict[str, Any]) -> str:
        """
        Execute a registered tool by name with the given input.

        Args:
            name: The name of the tool to execute.
            input_data: The input parameters passed by Claude for this tool call.

        Returns:
            str: The string result of the tool execution.

        Raises:
            ToolExecutionError: If the tool is not found or execution fails.
        """
        # Check that the requested tool exists in the registry
        if name not in self._handlers:
            error_message = f"Tool '{name}' is not registered in the registry"
            logger.error(error_message)
            raise ToolExecutionError(error_message)

        try:
            logger.debug("Executing tool '%s' with input: %s", name, json.dumps(input_data))
            # Invoke the handler function with the provided input data
            result = self._handlers[name](input_data)
            logger.info("Tool '%s' executed successfully", name)
            return str(result)
        except ToolExecutionError:
            # Re-raise tool execution errors without wrapping
            raise
        except Exception as exc:
            # Wrap unexpected errors in a ToolExecutionError for consistent handling
            error_message = f"Tool '{name}' execution failed: {exc}"
            logger.error(error_message)
            raise ToolExecutionError(error_message) from exc


def create_default_tool_registry() -> ToolRegistry:
    """
    Create a tool registry pre-loaded with example demonstration tools.

    Returns:
        ToolRegistry: A registry containing sample tools for testing and demonstration.
    """
    registry = ToolRegistry()

    # Register a simple calculator tool for arithmetic operations
    registry.register(
        name="calculator",
        description="Perform basic arithmetic calculations. Supports add, subtract, multiply, divide.",
        input_schema={
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["add", "subtract", "multiply", "divide"],
                    "description": "The arithmetic operation to perform",
                },
                "operand_a": {"type": "number", "description": "The first operand"},
                "operand_b": {"type": "number", "description": "The second operand"},
            },
            "required": ["operation", "operand_a", "operand_b"],
        },
        handler=_handle_calculator,
    )

    # Register a tool that returns the current UTC timestamp
    registry.register(
        name="get_current_time",
        description="Get the current date and time in UTC ISO 8601 format.",
        input_schema={
            "type": "object",
            "properties": {},
            "required": [],
        },
        handler=_handle_get_current_time,
    )

    return registry


def _handle_calculator(input_data: dict[str, Any]) -> str:
    """
    Handle a calculator tool invocation by performing the requested arithmetic.

    Args:
        input_data: Dictionary containing 'operation', 'operand_a', and 'operand_b'.

    Returns:
        str: The calculation result as a formatted string.

    Raises:
        ToolExecutionError: If division by zero is attempted or operation is unknown.
    """
    # Extract the operation and operands from the input
    operation = input_data["operation"]
    operand_a = float(input_data["operand_a"])
    operand_b = float(input_data["operand_b"])

    # Perform the requested arithmetic operation
    if operation == "add":
        result = operand_a + operand_b
    elif operation == "subtract":
        result = operand_a - operand_b
    elif operation == "multiply":
        result = operand_a * operand_b
    elif operation == "divide":
        # Guard against division by zero
        if operand_b == 0:
            raise ToolExecutionError("Division by zero is not allowed")
        result = operand_a / operand_b
    else:
        raise ToolExecutionError(f"Unknown operation: {operation}")

    return f"{operand_a} {operation} {operand_b} = {result}"


def _handle_get_current_time(input_data: dict[str, Any]) -> str:
    """
    Handle a get_current_time tool invocation by returning the current UTC time.

    Args:
        input_data: Empty dictionary (this tool requires no input parameters).

    Returns:
        str: The current UTC time in ISO 8601 format.
    """
    # Return the current UTC timestamp in ISO format
    current_time = datetime.now(UTC).isoformat()
    return f"Current UTC time: {current_time}"
