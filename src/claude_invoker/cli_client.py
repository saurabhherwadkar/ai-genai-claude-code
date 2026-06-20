"""
Claude Code CLI subprocess client module.

Provides a wrapper for invoking the Claude Code CLI as a subprocess,
supporting single-shot prompts and JSON-formatted output parsing.
"""

import logging
import subprocess

from claude_invoker.config import Settings
from claude_invoker.exceptions import CLIClientError
from claude_invoker.logger import setup_logger
from claude_invoker.models import CLIResponse


class ClaudeCLIClient:
    """
    Client for invoking Claude Code via the CLI subprocess.

    Wraps the `claude` command-line tool, providing methods for
    single-shot prompts, JSON output, and conversation continuations.

    Attributes:
        _settings: Application configuration settings.
        _logger: Logger for CLI operations.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """
        Initialize the CLI client with the given settings.

        Args:
            settings: Optional Settings instance. If None, loads from environment.
        """
        # Load settings from environment if not provided
        self._settings = settings or Settings()
        self._logger: logging.Logger = setup_logger(__name__, self._settings)
        self._logger.info("ClaudeCLIClient initialized (cli_path=%s)", self._settings.claude_cli_path)

    def send_prompt(self, prompt: str, system_prompt: str = "", output_format: str = "text") -> CLIResponse:
        """
        Send a single prompt to Claude Code CLI and return the response.

        Uses the --print flag for non-interactive single-shot execution.

        Args:
            prompt: The user's prompt text to send.
            system_prompt: Optional system prompt to prepend.
            output_format: Output format - 'text' for plain text, 'json' for structured JSON.

        Returns:
            CLIResponse: The parsed CLI output with text, exit code, and error status.

        Raises:
            CLIClientError: If the CLI is not found or returns unexpected output.
        """
        self._logger.info("Sending prompt to Claude CLI (format=%s)", output_format)

        # Build the command arguments for the CLI invocation
        command = self._build_command(prompt, system_prompt, output_format)

        # Execute the subprocess and capture output
        return self._execute_command(command)

    def send_prompt_with_context(self, prompt: str, context_files: list[str], system_prompt: str = "") -> CLIResponse:
        """
        Send a prompt along with file paths as context to the CLI.

        Claude Code will read the specified files and use them as context.

        Args:
            prompt: The user's prompt text.
            context_files: List of file paths to include as context.
            system_prompt: Optional system prompt.

        Returns:
            CLIResponse: The parsed CLI output.

        Raises:
            CLIClientError: If the CLI execution fails.
        """
        self._logger.info("Sending prompt with %d context files", len(context_files))

        # Build the prompt with file context references
        full_prompt = self._build_prompt_with_files(prompt, context_files)

        # Build and execute the command
        command = self._build_command(full_prompt, system_prompt, "text")
        return self._execute_command(command)

    def check_cli_available(self) -> bool:
        """
        Verify that the Claude Code CLI is installed and accessible.

        Returns:
            bool: True if the CLI responds to --version, False otherwise.
        """
        try:
            # Run the version command to check CLI availability
            result = subprocess.run(
                [self._settings.claude_cli_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            is_available = result.returncode == 0
            self._logger.info("CLI availability check: %s", "available" if is_available else "not found")
            return is_available
        except FileNotFoundError:
            self._logger.warning("Claude CLI not found at path: %s", self._settings.claude_cli_path)
            return False
        except subprocess.TimeoutExpired:
            self._logger.warning("Claude CLI version check timed out")
            return False

    def _build_command(self, prompt: str, system_prompt: str, output_format: str) -> list[str]:
        """
        Build the CLI command arguments list.

        Args:
            prompt: The user prompt text.
            system_prompt: The system prompt text (empty string if not used).
            output_format: The desired output format ('text' or 'json').

        Returns:
            list[str]: The complete command as a list of arguments.
        """
        # Start with the base command and --print flag for non-interactive mode
        command = [self._settings.claude_cli_path, "--print"]

        # Add the prompt using the -p flag
        command.extend(["-p", prompt])

        # Add system prompt if provided
        if system_prompt:
            command.extend(["--system-prompt", system_prompt])

        # Add JSON output format if requested
        if output_format == "json":
            command.extend(["--output-format", "json"])

        self._logger.debug("Built CLI command: %s", " ".join(command[:4]) + "...")
        return command

    def _execute_command(self, command: list[str]) -> CLIResponse:
        """
        Execute the CLI command as a subprocess and parse the output.

        Args:
            command: The complete command arguments list.

        Returns:
            CLIResponse: The parsed output from the CLI execution.

        Raises:
            CLIClientError: If the subprocess cannot be started or times out.
        """
        try:
            # Run the subprocess with a generous timeout for long responses
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300,
            )

            # Parse the result into our response model
            response = CLIResponse(
                text=result.stdout.strip(),
                exit_code=result.returncode,
                is_error=result.returncode != 0,
                raw_output=result.stdout,
            )

            # Log any stderr output as a warning
            if result.stderr:
                self._logger.warning("CLI stderr: %s", result.stderr.strip())

            # Log based on success or failure
            if response.is_error:
                self._logger.error("CLI returned non-zero exit code: %d", response.exit_code)
            else:
                self._logger.info("CLI command completed successfully")

            return response

        except FileNotFoundError as exc:
            error_message = f"Claude CLI not found at '{self._settings.claude_cli_path}'. Is it installed?"
            self._logger.error(error_message)
            raise CLIClientError(error_message) from exc
        except subprocess.TimeoutExpired as exc:
            error_message = "Claude CLI command timed out after 300 seconds"
            self._logger.error(error_message)
            raise CLIClientError(error_message) from exc
        except OSError as exc:
            error_message = f"Failed to execute Claude CLI: {exc}"
            self._logger.error(error_message)
            raise CLIClientError(error_message) from exc

    def _build_prompt_with_files(self, prompt: str, context_files: list[str]) -> str:
        """
        Build a prompt string that references context files for Claude to read.

        Args:
            prompt: The original user prompt.
            context_files: List of file paths to include as context references.

        Returns:
            str: The combined prompt with file context instructions.
        """
        # Build a context block listing the files Claude should consider
        file_references = "\n".join(f"- {file_path}" for file_path in context_files)
        combined_prompt = f"Consider the following files as context:\n{file_references}\n\n{prompt}"
        return combined_prompt
