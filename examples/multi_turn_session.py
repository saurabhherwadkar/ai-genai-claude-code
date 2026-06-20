"""
Multi-turn session example demonstrating persistent conversations.

Shows how to:
1. Create a new session and have a conversation
2. Save the session to disk (with full message history)
3. Reload the session later and continue the conversation
4. Claude retains all prior context from the saved messages

This pattern is useful for:
- CI/CD pipelines that span multiple stages (review -> fix -> verify)
- Interactive assistants that resume across program restarts
- Long-running analysis where you add context over time
- Code review workflows where you iterate on feedback

Usage:
    # First run - creates a new session
    python examples/multi_turn_session.py

    # Subsequent runs - reloads and continues the conversation
    python examples/multi_turn_session.py
"""

import sys
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from claude_invoker.api_client import ClaudeAPIClient
from claude_invoker.config import Settings
from claude_invoker.session_manager import SessionManager

# The session ID to reuse across runs (change to start a fresh session)
SESSION_ID = "example-code-review-session"

# System prompt that persists with the session
SYSTEM_PROMPT = """You are a senior software architect helping with an ongoing code review.
You remember all prior context from our conversation.
When I share code, analyze it and track issues across our discussion.
Reference prior findings when relevant."""


def create_new_session(client: ClaudeAPIClient, manager: SessionManager) -> None:
    """
    Demonstrate creating a new session and having the first interaction.

    Args:
        client: The initialized Claude API client.
        manager: The session manager for persistence.
    """
    print("=" * 60)
    print("CREATING NEW SESSION")
    print("=" * 60)
    print()

    # Create a new session with the system prompt and model configuration
    session = manager.create_session(
        session_id=SESSION_ID,
        system_prompt=SYSTEM_PROMPT,
        model=client._settings.claude_model,
        metadata={"purpose": "code-review", "project": "claude-invoker"},
    )

    # --- Turn 1: Share initial code for review ---
    user_message_1 = """Please review this Python function:

```python
def process_data(data, db):
    results = []
    for item in data:
        query = "SELECT * FROM users WHERE id = " + str(item['user_id'])
        user = db.execute(query)
        if user:
            results.append(user)
    return results
```

What issues do you see?"""

    print(f"[Turn 1] User: {user_message_1[:80]}...")
    print()

    # Add user message to session history
    session.add_user_message(user_message_1)

    # Send the full conversation to Claude (system prompt + all messages)
    response = client.send_message(
        prompt=user_message_1,
        system_prompt=session.system_prompt,
    )

    # Add assistant response to session history
    session.add_assistant_message(response.text)
    # Track token usage for cost monitoring
    session.add_token_usage(response.usage.input_tokens, response.usage.output_tokens)

    print(f"[Turn 1] Claude: {response.text[:200]}...")
    print()

    # --- Turn 2: Ask a follow-up question ---
    user_message_2 = "Can you show me the fixed version of that function using parameterized queries?"

    print(f"[Turn 2] User: {user_message_2}")
    print()

    # Add to session history
    session.add_user_message(user_message_2)

    # For multi-turn, we need to send the FULL conversation history
    # The API is stateless - it needs all prior messages to have context
    response_2 = _send_with_full_history(client, session)

    # Add response and track tokens
    session.add_assistant_message(response_2.text)
    session.add_token_usage(response_2.usage.input_tokens, response_2.usage.output_tokens)

    print(f"[Turn 2] Claude: {response_2.text[:200]}...")
    print()

    # Save the session to disk for future reuse
    saved_path = manager.save_session(session)
    print("-" * 60)
    print(f"Session saved to: {saved_path}")
    print(f"Session ID: {session.session_id}")
    print(f"Turns completed: {session.get_turn_count()}")
    print(f"Total tokens used: {session.total_input_tokens + session.total_output_tokens}")
    print()
    print("Run this script again to CONTINUE the conversation from where we left off.")


def resume_existing_session(client: ClaudeAPIClient, manager: SessionManager) -> None:
    """
    Demonstrate loading a saved session and continuing the conversation.

    Args:
        client: The initialized Claude API client.
        manager: The session manager for persistence.
    """
    print("=" * 60)
    print("RESUMING EXISTING SESSION")
    print("=" * 60)
    print()

    # Load the previously saved session from disk
    session = manager.load_session(SESSION_ID)

    print(f"Session loaded: {session.session_id}")
    print(f"Prior turns: {session.get_turn_count()}")
    print(f"Prior tokens used: {session.total_input_tokens + session.total_output_tokens}")
    print(f"Created at: {session.created_at}")
    print(f"Last updated: {session.updated_at}")
    print()

    # --- Turn 3: Continue the conversation with full prior context ---
    user_message_3 = (
        "Now based on the SQL injection issue you found earlier, "
        "what other security concerns should I look for in this codebase? "
        "Give me a checklist of 5 items."
    )

    print(f"[Turn {session.get_turn_count() + 1}] User: {user_message_3}")
    print()

    # Add to session history
    session.add_user_message(user_message_3)

    # Send the FULL conversation history - Claude sees all prior context
    # including the code we shared in Turn 1 and the fix from Turn 2
    response = _send_with_full_history(client, session)

    # Add response to history
    session.add_assistant_message(response.text)
    session.add_token_usage(response.usage.input_tokens, response.usage.output_tokens)

    print(f"[Turn {session.get_turn_count()}] Claude:")
    print(response.text)
    print()

    # Save the updated session back to disk
    manager.save_session(session)

    print("-" * 60)
    print(f"Session updated and saved ({session.get_turn_count()} turns total)")
    print(f"Cumulative tokens: {session.total_input_tokens + session.total_output_tokens}")
    print()
    print("The conversation history is preserved. Run again to keep adding turns.")


def _send_with_full_history(client: ClaudeAPIClient, session) -> object:
    """
    Send the full conversation history to Claude for a context-aware response.

    This is the key pattern: because the API is stateless, we must
    replay ALL prior messages on every request. The session manager
    stores this history so we can reload it across program runs.

    Args:
        client: The Claude API client.
        session: The session containing the full message history.

    Returns:
        ChatResponse: Claude's response with full conversational context.
    """
    import anthropic

    # Build the raw API call with the full messages array from the session
    # This is where the "stateless API + saved session" pattern comes together
    raw_client = anthropic.Anthropic(api_key=client._settings.anthropic_api_key)

    # Send ALL messages in the session history - this gives Claude full context
    response = raw_client.messages.create(
        model=session.model or client._settings.claude_model,
        max_tokens=client._settings.claude_max_tokens,
        system=session.system_prompt,
        messages=session.messages,  # <-- THE FULL HISTORY from all prior turns
    )

    # Parse into our response model
    from claude_invoker.models import ChatResponse, TokenUsage

    text_parts = [block.text for block in response.content if block.type == "text"]
    return ChatResponse(
        text="\n".join(text_parts),
        model=response.model,
        stop_reason=response.stop_reason or "",
        usage=TokenUsage(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        ),
    )


def main() -> None:
    """
    Run the multi-turn session example.

    On the first run, creates a new session with 2 turns.
    On subsequent runs, loads the session and adds another turn.
    """
    # Initialize settings and client
    settings = Settings()
    client = ClaudeAPIClient(settings=settings)

    # Initialize the session manager with a storage directory
    manager = SessionManager(sessions_dir="sessions", settings=settings)

    # Check if a session already exists
    if manager.session_exists(SESSION_ID):
        # Resume the existing conversation
        resume_existing_session(client, manager)
    else:
        # Start a brand new conversation
        create_new_session(client, manager)


if __name__ == "__main__":
    main()
