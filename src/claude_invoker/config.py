"""
Configuration module for the Claude Invoker application.

Loads settings from environment variables and .env files,
providing a centralized configuration management layer.
"""

import logging
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and .env file.

    Attributes:
        anthropic_api_key: The API key for authenticating with the Anthropic API.
        claude_model: The Claude model identifier to use for API requests.
        claude_max_tokens: Maximum number of tokens in the response.
        log_level: The logging level for the application.
        claude_cli_path: Path to the Claude Code CLI executable.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Anthropic API configuration
    anthropic_api_key: str = ""

    # Model configuration
    claude_model: str = "claude-sonnet-4-6"
    claude_max_tokens: int = 16000

    # Logging configuration
    log_level: str = "INFO"

    # CLI configuration
    claude_cli_path: str = "claude"

    def get_log_level(self) -> int:
        """
        Convert the string log level to a logging module constant.

        Returns:
            int: The numeric logging level (e.g., logging.INFO).
        """
        # Map string level name to the corresponding logging constant
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARN": logging.WARNING,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
        }
        return level_map.get(self.log_level.upper(), logging.INFO)

    def validate_api_key(self) -> bool:
        """
        Check whether the Anthropic API key is configured.

        Returns:
            bool: True if the API key is set and non-empty, False otherwise.
        """
        return bool(self.anthropic_api_key)

    def get_env_file_path(self) -> Path:
        """
        Get the path to the .env file.

        Returns:
            Path: The resolved path to the .env configuration file.
        """
        return Path(".env").resolve()
