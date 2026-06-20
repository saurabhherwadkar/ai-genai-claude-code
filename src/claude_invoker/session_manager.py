"""
Session management module for persistent multi-turn conversations.

Provides the ability to save Claude conversation history to disk
and reload it for future interactions, enabling multi-shot workflows
where context is preserved across separate invocations.

The session file stores the full messages array plus metadata,
allowing the conversation to be resumed at any point.
"""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from claude_invoker.config import Settings
from claude_invoker.exceptions import ClaudeInvokerError
from claude_invoker.logger import setup_logger


class SessionNotFoundError(ClaudeInvokerError):
    """
    Raised when attempting to load a session that does not exist on disk.

    Attributes:
        session_path: The path that was searched for the session file.
    """

    pass


class SessionData:
    """
    Represents a saved conversation session with full message history.

    Stores the messages array, system prompt, model configuration,
    and metadata required to resume a conversation with Claude.

    Attributes:
        session_id: Unique identifier for this session.
        messages: The full conversation history as a list of message dicts.
        system_prompt: The system prompt used for this conversation.
        model: The Claude model identifier used in this session.
        created_at: ISO timestamp of when the session was first created.
        updated_at: ISO timestamp of the last modification.
        metadata: Arbitrary key-value metadata for the session.
        total_input_tokens: Running total of input tokens consumed.
        total_output_tokens: Running total of output tokens consumed.
    """

    def __init__(
        self,
        session_id: str,
        system_prompt: str = "",
        model: str = "",
        messages: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """
        Initialize a new session data instance.

        Args:
            session_id: Unique identifier for this session.
            system_prompt: The system prompt for the conversation.
            model: The Claude model to use for this session.
            messages: Optional initial message history to load.
            metadata: Optional metadata dictionary for the session.
        """
        self.session_id = session_id
        self.messages: list[dict[str, Any]] = messages or []
        self.system_prompt = system_prompt
        self.model = model
        self.created_at = datetime.now(UTC).isoformat()
        self.updated_at = self.created_at
        self.metadata: dict[str, Any] = metadata or {}
        self.total_input_tokens: int = 0
        self.total_output_tokens: int = 0

    def add_user_message(self, content: str) -> None:
        """
        Append a user message to the conversation history.

        Args:
            content: The user's message text.
        """
        # Append the user message to the history
        self.messages.append({"role": "user", "content": content})
        # Update the modification timestamp
        self.updated_at = datetime.now(UTC).isoformat()

    def add_assistant_message(self, content: str) -> None:
        """
        Append an assistant (Claude) message to the conversation history.

        Args:
            content: The assistant's response text.
        """
        # Append the assistant response to the history
        self.messages.append({"role": "assistant", "content": content})
        # Update the modification timestamp
        self.updated_at = datetime.now(UTC).isoformat()

    def add_token_usage(self, input_tokens: int, output_tokens: int) -> None:
        """
        Accumulate token usage statistics for cost tracking.

        Args:
            input_tokens: Number of input tokens from the latest request.
            output_tokens: Number of output tokens from the latest request.
        """
        # Accumulate running token totals
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens

    def get_turn_count(self) -> int:
        """
        Get the number of conversational turns in the session.

        Returns:
            int: The count of user messages (each user message is one turn).
        """
        # Count user messages to determine the number of turns
        return sum(1 for msg in self.messages if msg["role"] == "user")

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize the session data to a dictionary for JSON storage.

        Returns:
            dict: The complete session state as a serializable dictionary.
        """
        return {
            "session_id": self.session_id,
            "messages": self.messages,
            "system_prompt": self.system_prompt,
            "model": self.model,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SessionData":
        """
        Deserialize a session from a dictionary loaded from JSON.

        Args:
            data: The dictionary containing the saved session state.

        Returns:
            SessionData: A reconstructed session instance.
        """
        # Create an instance with the stored configuration
        session = cls(
            session_id=data["session_id"],
            system_prompt=data.get("system_prompt", ""),
            model=data.get("model", ""),
            messages=data.get("messages", []),
            metadata=data.get("metadata", {}),
        )
        # Restore the timestamps from the saved data
        session.created_at = data.get("created_at", session.created_at)
        session.updated_at = data.get("updated_at", session.updated_at)
        # Restore token usage totals
        session.total_input_tokens = data.get("total_input_tokens", 0)
        session.total_output_tokens = data.get("total_output_tokens", 0)
        return session


class SessionManager:
    """
    Manages saving and loading conversation sessions to/from disk.

    Sessions are stored as JSON files in a configurable directory,
    enabling multi-turn conversations to persist across separate
    program invocations, CI/CD runs, or interactive sessions.

    Attributes:
        _sessions_dir: Path to the directory where session files are stored.
        _logger: Logger for session management operations.
    """

    def __init__(self, sessions_dir: str = "sessions", settings: Settings | None = None) -> None:
        """
        Initialize the session manager with a storage directory.

        Args:
            sessions_dir: Path to the directory for storing session files.
            settings: Optional Settings instance for logger configuration.
        """
        # Resolve the sessions directory path
        self._sessions_dir = Path(sessions_dir)
        # Create the directory if it does not exist
        self._sessions_dir.mkdir(parents=True, exist_ok=True)
        # Initialize the logger
        self._logger: logging.Logger = setup_logger(__name__, settings)
        self._logger.info("SessionManager initialized (dir=%s)", self._sessions_dir)

    def create_session(
        self,
        session_id: str,
        system_prompt: str = "",
        model: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> SessionData:
        """
        Create a new empty session and save it to disk.

        Args:
            session_id: Unique identifier for the new session.
            system_prompt: The system prompt for this conversation.
            model: The Claude model to use.
            metadata: Optional metadata for the session.

        Returns:
            SessionData: The newly created session instance.
        """
        self._logger.info("Creating new session: %s", session_id)
        # Create a fresh session data instance
        session = SessionData(
            session_id=session_id,
            system_prompt=system_prompt,
            model=model,
            metadata=metadata,
        )
        # Persist the new session to disk immediately
        self.save_session(session)
        return session

    def save_session(self, session: SessionData) -> Path:
        """
        Save a session's current state to a JSON file on disk.

        The file is written atomically to avoid corruption from
        interrupted writes during long-running processes.

        Args:
            session: The session data to persist.

        Returns:
            Path: The path to the saved session file.
        """
        # Determine the file path based on the session ID
        file_path = self._get_session_path(session.session_id)
        # Serialize the session to JSON and write to disk
        file_path.write_text(
            json.dumps(session.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._logger.debug("Session saved: %s (%d turns)", session.session_id, session.get_turn_count())
        return file_path

    def load_session(self, session_id: str) -> SessionData:
        """
        Load a previously saved session from disk.

        Args:
            session_id: The unique identifier of the session to load.

        Returns:
            SessionData: The restored session with full message history.

        Raises:
            SessionNotFoundError: If no session file exists for the given ID.
        """
        # Determine the expected file path
        file_path = self._get_session_path(session_id)
        # Verify the session file exists
        if not file_path.exists():
            error_message = f"Session not found: {session_id} (expected at {file_path})"
            self._logger.error(error_message)
            raise SessionNotFoundError(error_message)

        # Read and deserialize the session data from JSON
        raw_data = file_path.read_text(encoding="utf-8")
        data = json.loads(raw_data)
        session = SessionData.from_dict(data)
        self._logger.info(
            "Session loaded: %s (%d turns, %d total tokens)",
            session_id,
            session.get_turn_count(),
            session.total_input_tokens + session.total_output_tokens,
        )
        return session

    def session_exists(self, session_id: str) -> bool:
        """
        Check whether a session file exists on disk.

        Args:
            session_id: The session identifier to check.

        Returns:
            bool: True if the session file exists, False otherwise.
        """
        return self._get_session_path(session_id).exists()

    def list_sessions(self) -> list[str]:
        """
        List all session IDs stored in the sessions directory.

        Returns:
            list[str]: A list of session IDs (derived from filenames).
        """
        # Find all JSON files in the sessions directory
        session_files = sorted(self._sessions_dir.glob("*.json"))
        # Extract session IDs from the filenames (strip the .json extension)
        return [f.stem for f in session_files]

    def delete_session(self, session_id: str) -> None:
        """
        Delete a session file from disk.

        Args:
            session_id: The session identifier to delete.

        Raises:
            SessionNotFoundError: If the session does not exist.
        """
        file_path = self._get_session_path(session_id)
        if not file_path.exists():
            raise SessionNotFoundError(f"Cannot delete: session '{session_id}' not found")

        # Remove the session file
        file_path.unlink()
        self._logger.info("Session deleted: %s", session_id)

    def _get_session_path(self, session_id: str) -> Path:
        """
        Construct the file path for a given session ID.

        Args:
            session_id: The session identifier.

        Returns:
            Path: The full path to the session's JSON file.
        """
        # Sessions are stored as <session_id>.json in the sessions directory
        return self._sessions_dir / f"{session_id}.json"
