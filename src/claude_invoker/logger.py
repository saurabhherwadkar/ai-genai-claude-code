"""
Logging configuration module for the Claude Invoker application.

Provides a centralized logger factory that configures log formatting,
handlers, and levels based on the application settings.
"""

import logging
import sys

from claude_invoker.config import Settings


def setup_logger(name: str, settings: Settings | None = None) -> logging.Logger:
    """
    Create and configure a logger instance with consistent formatting.

    Args:
        name: The name for the logger, typically the module's __name__.
        settings: Optional Settings instance for log level configuration.

    Returns:
        logging.Logger: A configured logger ready for use.
    """
    # Create the logger with the given name
    logger = logging.getLogger(name)

    # Determine the log level from settings or default to INFO
    if settings is not None:
        log_level = settings.get_log_level()
    else:
        log_level = logging.INFO

    # Set the logger's effective level
    logger.setLevel(log_level)

    # Avoid adding duplicate handlers if the logger is already configured
    if not logger.handlers:
        # Create a stream handler that writes to stdout
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)

        # Define a consistent log format with timestamp, level, module, and message
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)

        # Attach the handler to the logger
        logger.addHandler(handler)

    return logger
