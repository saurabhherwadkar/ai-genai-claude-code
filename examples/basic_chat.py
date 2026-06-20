"""
Basic chat example demonstrating a simple message exchange with Claude.

Shows how to initialize the API client, send a single message,
and read the structured response including token usage.
"""

from claude_invoker import ClaudeAPIClient, Settings


def main() -> None:
    """Run a basic chat interaction with Claude via the API."""
    # Load settings from environment and .env file
    settings = Settings()

    # Initialize the API client (validates the API key on creation)
    client = ClaudeAPIClient(settings=settings)

    # Send a simple prompt with a system instruction
    response = client.send_message(
        prompt="Explain the difference between a list and a tuple in Python in 3 sentences.",
        system_prompt="You are a concise Python instructor.",
    )

    # Display the response text
    print("=" * 60)
    print("Claude's Response:")
    print("=" * 60)
    print(response.text)
    print()

    # Display metadata about the response
    print(f"Model: {response.model}")
    print(f"Stop Reason: {response.stop_reason}")
    print(f"Input Tokens: {response.usage.input_tokens}")
    print(f"Output Tokens: {response.usage.output_tokens}")


if __name__ == "__main__":
    main()
