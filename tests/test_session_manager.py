"""
Unit tests for the session manager module.

Tests session creation, persistence, loading, listing,
deletion, and conversation history management.
"""

import json
from pathlib import Path

import pytest

from claude_invoker.session_manager import SessionData, SessionManager, SessionNotFoundError


class TestSessionData:
    """Tests for the SessionData model."""

    def test_create_empty_session(self) -> None:
        """Verify a new session starts with empty messages and zero tokens."""
        session = SessionData(session_id="test-001", system_prompt="Be helpful", model="claude-sonnet-4-6")

        assert session.session_id == "test-001"
        assert session.system_prompt == "Be helpful"
        assert session.model == "claude-sonnet-4-6"
        assert session.messages == []
        assert session.total_input_tokens == 0
        assert session.total_output_tokens == 0

    def test_add_user_message(self) -> None:
        """Verify user messages are appended to the history."""
        session = SessionData(session_id="test-002")

        session.add_user_message("Hello Claude")

        assert len(session.messages) == 1
        assert session.messages[0]["role"] == "user"
        assert session.messages[0]["content"] == "Hello Claude"

    def test_add_assistant_message(self) -> None:
        """Verify assistant messages are appended to the history."""
        session = SessionData(session_id="test-003")

        session.add_assistant_message("Hello! How can I help?")

        assert len(session.messages) == 1
        assert session.messages[0]["role"] == "assistant"
        assert session.messages[0]["content"] == "Hello! How can I help?"

    def test_multi_turn_conversation(self) -> None:
        """Verify a multi-turn conversation builds the correct history."""
        session = SessionData(session_id="test-004")

        # Simulate a 2-turn conversation
        session.add_user_message("What is Python?")
        session.add_assistant_message("Python is a programming language.")
        session.add_user_message("What is it used for?")
        session.add_assistant_message("Web development, data science, and more.")

        assert len(session.messages) == 4
        assert session.get_turn_count() == 2

    def test_add_token_usage_accumulates(self) -> None:
        """Verify token usage accumulates across multiple calls."""
        session = SessionData(session_id="test-005")

        session.add_token_usage(100, 50)
        session.add_token_usage(200, 75)

        assert session.total_input_tokens == 300
        assert session.total_output_tokens == 125

    def test_to_dict_and_from_dict_roundtrip(self) -> None:
        """Verify serialization and deserialization preserves all data."""
        # Build a session with some history
        original = SessionData(
            session_id="test-006",
            system_prompt="You are helpful",
            model="claude-sonnet-4-6",
            metadata={"project": "demo"},
        )
        original.add_user_message("Hello")
        original.add_assistant_message("Hi there!")
        original.add_token_usage(50, 25)

        # Serialize to dict and back
        data = original.to_dict()
        restored = SessionData.from_dict(data)

        # Verify all fields are preserved
        assert restored.session_id == "test-006"
        assert restored.system_prompt == "You are helpful"
        assert restored.model == "claude-sonnet-4-6"
        assert restored.metadata == {"project": "demo"}
        assert len(restored.messages) == 2
        assert restored.total_input_tokens == 50
        assert restored.total_output_tokens == 25
        assert restored.created_at == original.created_at

    def test_get_turn_count_with_no_messages(self) -> None:
        """Verify turn count is zero for an empty session."""
        session = SessionData(session_id="test-007")

        assert session.get_turn_count() == 0


class TestSessionManager:
    """Tests for the SessionManager class."""

    def test_create_and_load_session(self, tmp_path: Path) -> None:
        """Verify a session can be created, saved, and loaded back."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        # Create a session
        session = manager.create_session(
            session_id="my-session",
            system_prompt="Be concise",
            model="claude-sonnet-4-6",
        )

        # Add some conversation history
        session.add_user_message("Hello")
        session.add_assistant_message("Hi!")
        manager.save_session(session)

        # Load it back and verify
        loaded = manager.load_session("my-session")
        assert loaded.session_id == "my-session"
        assert loaded.system_prompt == "Be concise"
        assert len(loaded.messages) == 2
        assert loaded.messages[0]["content"] == "Hello"
        assert loaded.messages[1]["content"] == "Hi!"

    def test_load_nonexistent_session_raises_error(self, tmp_path: Path) -> None:
        """Verify loading a missing session raises SessionNotFoundError."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        with pytest.raises(SessionNotFoundError, match="Session not found"):
            manager.load_session("nonexistent-session")

    def test_session_exists(self, tmp_path: Path) -> None:
        """Verify session_exists returns True only when the file exists."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        # Should not exist initially
        assert manager.session_exists("my-session") is False

        # Create the session
        manager.create_session(session_id="my-session")

        # Should exist after creation
        assert manager.session_exists("my-session") is True

    def test_list_sessions(self, tmp_path: Path) -> None:
        """Verify listing returns all session IDs."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        # Create multiple sessions
        manager.create_session(session_id="alpha")
        manager.create_session(session_id="beta")
        manager.create_session(session_id="gamma")

        # List and verify
        sessions = manager.list_sessions()
        assert "alpha" in sessions
        assert "beta" in sessions
        assert "gamma" in sessions
        assert len(sessions) == 3

    def test_delete_session(self, tmp_path: Path) -> None:
        """Verify a session can be deleted from disk."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        # Create and then delete a session
        manager.create_session(session_id="to-delete")
        assert manager.session_exists("to-delete") is True

        manager.delete_session("to-delete")
        assert manager.session_exists("to-delete") is False

    def test_delete_nonexistent_session_raises_error(self, tmp_path: Path) -> None:
        """Verify deleting a missing session raises SessionNotFoundError."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        with pytest.raises(SessionNotFoundError, match="Cannot delete"):
            manager.delete_session("ghost")

    def test_save_preserves_updates(self, tmp_path: Path) -> None:
        """Verify that saving after updates preserves the new state."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        # Create a session and add some turns
        session = manager.create_session(session_id="evolving")
        session.add_user_message("Turn 1")
        session.add_assistant_message("Response 1")
        manager.save_session(session)

        # Add more turns and save again
        session.add_user_message("Turn 2")
        session.add_assistant_message("Response 2")
        session.add_token_usage(100, 50)
        manager.save_session(session)

        # Load and verify the latest state is persisted
        loaded = manager.load_session("evolving")
        assert loaded.get_turn_count() == 2
        assert len(loaded.messages) == 4
        assert loaded.total_input_tokens == 100

    def test_session_file_is_valid_json(self, tmp_path: Path) -> None:
        """Verify the session file on disk is valid, readable JSON."""
        manager = SessionManager(sessions_dir=str(tmp_path))

        session = manager.create_session(session_id="json-check", system_prompt="test")
        session.add_user_message("Hello")
        manager.save_session(session)

        # Read the raw file and parse as JSON
        file_path = tmp_path / "json-check.json"
        raw_content = file_path.read_text(encoding="utf-8")
        data = json.loads(raw_content)

        # Verify structure
        assert data["session_id"] == "json-check"
        assert data["system_prompt"] == "test"
        assert len(data["messages"]) == 1
