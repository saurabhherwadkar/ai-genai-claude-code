"""
Streaming example demonstrating real-time token-by-token output from Claude.

Shows how to use the streaming API to display responses as they are
generated, providing a better user experience for longer responses.
"""

import sys

from claude_invoker import ClaudeAPIClient, Settings


def main() -> None:
    """Run a streaming chat interaction with Claude via the API."""
    # Load settings from environment and .env file
    settings = Settings()

    # Initialize the API client
    client = ClaudeAPIClient(settings=settings)

    # Display a header before streaming begins
    print("=" * 60)
    print("Streaming Response from Claude:")
    print("=" * 60)

    # Stream the response and print each chunk immediately as it arrives
    for chunk in client.stream_message(
        prompt="Write a short poem about programming in Python.",
        system_prompt="You are a creative poet who writes about technology.",
    ):
        # Use sys.stdout.write to avoid newlines between chunks
        sys.stdout.write(chunk)
        # Flush to ensure immediate display without buffering
        sys.stdout.flush()

    # Print a newline after streaming completes
    print()
    print("=" * 60)
    print("Streaming complete.")


if __name__ == "__main__":
    main()
