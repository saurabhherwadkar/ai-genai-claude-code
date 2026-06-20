"""
Tool use example demonstrating an agentic loop with custom tools.

Shows how to register tools in a ToolRegistry, run the agentic loop,
and let Claude autonomously call tools to answer a question.
"""

from claude_invoker import ClaudeAPIClient, Settings
from claude_invoker.tools import create_default_tool_registry


def main() -> None:
    """Run an agentic tool-use loop with Claude calling registered tools."""
    # Load settings from environment and .env file
    settings = Settings()

    # Initialize the API client
    client = ClaudeAPIClient(settings=settings)

    # Create a tool registry pre-loaded with example tools (calculator, get_current_time)
    tool_registry = create_default_tool_registry()

    # Run the agentic loop with a prompt that will trigger tool usage
    print("=" * 60)
    print("Running Agentic Loop with Tools:")
    print("=" * 60)
    print()
    print("Prompt: What is 42 multiplied by 17? Also, what time is it right now?")
    print()

    # The agentic loop will call tools as needed until Claude has a final answer
    response = client.run_agentic_loop(
        prompt="What is 42 multiplied by 17? Also, what time is it right now?",
        tool_registry=tool_registry,
        system_prompt="Use the available tools to answer questions accurately.",
        max_iterations=5,
    )

    # Display the final response after all tools have been used
    print("Claude's Final Response:")
    print("-" * 40)
    print(response.text)
    print()
    print(f"Model: {response.model}")
    print(f"Stop Reason: {response.stop_reason}")
    print(f"Total Input Tokens: {response.usage.input_tokens}")
    print(f"Total Output Tokens: {response.usage.output_tokens}")


if __name__ == "__main__":
    main()
