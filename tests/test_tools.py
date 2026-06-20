"""
Unit tests for the tool registry and built-in tool handlers.

Tests tool registration, execution, error handling, and the
default tool implementations (calculator, get_current_time).
"""

import pytest

from claude_invoker.exceptions import ToolExecutionError
from claude_invoker.tools import ToolRegistry, create_default_tool_registry


class TestToolRegistry:
    """Tests for the ToolRegistry class."""

    def test_register_and_retrieve_tool(self) -> None:
        """Verify that a registered tool appears in the tool definitions."""
        registry = ToolRegistry()

        # Register a simple test tool
        registry.register(
            name="test_tool",
            description="A test tool",
            input_schema={"type": "object", "properties": {}, "required": []},
            handler=lambda data: "test result",
        )

        # Verify the tool definition is retrievable
        definitions = registry.get_tool_definitions()
        assert len(definitions) == 1
        assert definitions[0]["name"] == "test_tool"
        assert definitions[0]["description"] == "A test tool"

    def test_execute_registered_tool(self) -> None:
        """Verify that executing a registered tool calls its handler."""
        registry = ToolRegistry()

        # Register a tool that echoes its input
        registry.register(
            name="echo",
            description="Echoes input",
            input_schema={"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"]},
            handler=lambda data: f"Echo: {data['message']}",
        )

        # Execute the tool and verify the output
        result = registry.execute("echo", {"message": "hello"})
        assert result == "Echo: hello"

    def test_execute_unregistered_tool_raises_error(self) -> None:
        """Verify that executing an unknown tool raises ToolExecutionError."""
        registry = ToolRegistry()

        # Attempting to execute a non-existent tool should raise an error
        with pytest.raises(ToolExecutionError, match="not registered"):
            registry.execute("nonexistent_tool", {})

    def test_execute_tool_with_failing_handler(self) -> None:
        """Verify that a handler exception is wrapped in ToolExecutionError."""
        registry = ToolRegistry()

        # Register a tool whose handler always raises an exception
        def failing_handler(data: dict) -> str:
            raise ValueError("Something broke")

        registry.register(
            name="broken_tool",
            description="Always fails",
            input_schema={"type": "object", "properties": {}, "required": []},
            handler=failing_handler,
        )

        # The execution should wrap the ValueError in a ToolExecutionError
        with pytest.raises(ToolExecutionError, match="execution failed"):
            registry.execute("broken_tool", {})

    def test_get_tool_definitions_returns_empty_for_new_registry(self) -> None:
        """Verify that a new registry has no tool definitions."""
        registry = ToolRegistry()

        assert registry.get_tool_definitions() == []


class TestDefaultToolRegistry:
    """Tests for the pre-loaded default tool registry."""

    def test_default_registry_has_two_tools(self) -> None:
        """Verify that the default registry contains both example tools."""
        registry = create_default_tool_registry()
        definitions = registry.get_tool_definitions()

        # Should contain calculator and get_current_time
        assert len(definitions) == 2
        tool_names = [d["name"] for d in definitions]
        assert "calculator" in tool_names
        assert "get_current_time" in tool_names

    def test_calculator_add_operation(self) -> None:
        """Verify the calculator tool performs addition correctly."""
        registry = create_default_tool_registry()

        result = registry.execute("calculator", {"operation": "add", "operand_a": 5, "operand_b": 3})
        assert "8" in result

    def test_calculator_subtract_operation(self) -> None:
        """Verify the calculator tool performs subtraction correctly."""
        registry = create_default_tool_registry()

        result = registry.execute("calculator", {"operation": "subtract", "operand_a": 10, "operand_b": 4})
        assert "6" in result

    def test_calculator_multiply_operation(self) -> None:
        """Verify the calculator tool performs multiplication correctly."""
        registry = create_default_tool_registry()

        result = registry.execute("calculator", {"operation": "multiply", "operand_a": 7, "operand_b": 6})
        assert "42" in result

    def test_calculator_divide_operation(self) -> None:
        """Verify the calculator tool performs division correctly."""
        registry = create_default_tool_registry()

        result = registry.execute("calculator", {"operation": "divide", "operand_a": 10, "operand_b": 2})
        assert "5" in result

    def test_calculator_division_by_zero_raises_error(self) -> None:
        """Verify that dividing by zero raises ToolExecutionError."""
        registry = create_default_tool_registry()

        with pytest.raises(ToolExecutionError, match="Division by zero"):
            registry.execute("calculator", {"operation": "divide", "operand_a": 10, "operand_b": 0})

    def test_calculator_unknown_operation_raises_error(self) -> None:
        """Verify that an unknown operation raises ToolExecutionError."""
        registry = create_default_tool_registry()

        with pytest.raises(ToolExecutionError, match="Unknown operation"):
            registry.execute("calculator", {"operation": "modulo", "operand_a": 10, "operand_b": 3})

    def test_get_current_time_returns_utc_string(self) -> None:
        """Verify the get_current_time tool returns a UTC timestamp string."""
        registry = create_default_tool_registry()

        result = registry.execute("get_current_time", {})
        assert "UTC" in result
        assert "Current UTC time:" in result
