"""
Claude Invoker - A Python library to invoke Claude programmatically.

This package provides two approaches for interacting with Claude:
1. Direct API calls via the Anthropic Python SDK (api_client module)
2. Subprocess invocation of the Claude Code CLI (cli_client module)
3. Persistent multi-turn sessions via the session manager (session_manager module)
"""

from claude_invoker.api_client import ClaudeAPIClient
from claude_invoker.cli_client import ClaudeCLIClient
from claude_invoker.config import Settings
from claude_invoker.session_manager import SessionData, SessionManager

__all__ = ["ClaudeAPIClient", "ClaudeCLIClient", "Settings", "SessionManager", "SessionData"]
