"""
CLI invocation example demonstrating subprocess-based Claude Code usage.

Shows how to invoke the Claude Code CLI as a subprocess for single-shot
prompts, useful when you want to leverage Claude Code's built-in tools
(file editing, bash, etc.) without reimplementing them.
"""

from claude_invoker import ClaudeCLIClient, Settings


def main() -> None:
    """Run a Claude Code CLI invocation via subprocess."""
    # Load settings from environment and .env file
    settings = Settings()

    # Initialize the CLI client
    client = ClaudeCLIClient(settings=settings)

    # First, check if the CLI is available on this system
    print("=" * 60)
    print("Claude Code CLI Invocation Example")
    print("=" * 60)
    print()

    # Verify CLI availability before attempting to use it
    if not client.check_cli_available():
        print("ERROR: Claude Code CLI is not installed or not on PATH.")
        print("Install it with: npm install -g @anthropic-ai/claude-code")
        print("Or set CLAUDE_CLI_PATH in your .env file.")
        return

    print("CLI is available. Sending prompt...")
    print()

    # Send a simple prompt via the CLI
    response = client.send_prompt(
        prompt="List 3 best practices for Python error handling in one sentence each.",
        system_prompt="You are a concise Python expert.",
    )

    # Display the CLI response
    if response.is_error:
        print(f"ERROR (exit code {response.exit_code}):")
        print(response.text)
    else:
        print("Claude's Response:")
        print("-" * 40)
        print(response.text)

    print()
    print(f"Exit Code: {response.exit_code}")


if __name__ == "__main__":
    main()
