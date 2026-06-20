"""
Automated code review script for CI/CD pipelines.

Sends the git diff of a pull request or merge request to Claude,
receives structured feedback, and outputs it in a format suitable
for posting as PR comments or pipeline annotations.

Usage:
    python cicd/scripts/code_review.py --diff-file <path> [--output-format text|json|markdown]
"""

import argparse
import json
import sys
from pathlib import Path

# Add the src directory to the Python path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))

from claude_invoker.api_client import ClaudeAPIClient
from claude_invoker.config import Settings
from claude_invoker.exceptions import APIClientError
from claude_invoker.logger import setup_logger

# System prompt instructing Claude to perform a code review
CODE_REVIEW_SYSTEM_PROMPT = """You are an expert code reviewer in a CI/CD pipeline.
Analyze the provided git diff and provide actionable feedback.

Your review should cover:
1. **Bugs and Logic Errors** - Identify potential bugs, race conditions, or logic flaws.
2. **Security Issues** - Flag potential vulnerabilities (injection, XSS, hardcoded secrets, etc.).
3. **Performance** - Note inefficient patterns or unnecessary allocations.
4. **Code Quality** - Suggest improvements for readability, naming, and structure.
5. **Best Practices** - Flag deviations from common language/framework conventions.

Format your response as a structured review with sections for each category.
Only include sections where you have findings. Be concise and actionable.
If the code looks good, say so briefly."""


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments for the code review script.

    Returns:
        argparse.Namespace: Parsed arguments containing diff_file and output_format.
    """
    parser = argparse.ArgumentParser(description="Run Claude-powered code review on a git diff")
    parser.add_argument(
        "--diff-file",
        type=str,
        required=True,
        help="Path to the file containing the git diff to review",
    )
    parser.add_argument(
        "--output-format",
        type=str,
        choices=["text", "json", "markdown"],
        default="markdown",
        help="Output format for the review results (default: markdown)",
    )
    parser.add_argument(
        "--max-diff-lines",
        type=int,
        default=5000,
        help="Maximum number of diff lines to send (default: 5000)",
    )
    return parser.parse_args()


def load_diff_content(diff_file_path: str, max_lines: int) -> str:
    """
    Load the git diff content from a file, truncating if too large.

    Args:
        diff_file_path: Path to the diff file.
        max_lines: Maximum number of lines to include.

    Returns:
        str: The diff content, possibly truncated with a notice.
    """
    # Read the diff file content
    diff_path = Path(diff_file_path)
    if not diff_path.exists():
        raise FileNotFoundError(f"Diff file not found: {diff_file_path}")

    # Read all lines from the diff
    lines = diff_path.read_text(encoding="utf-8").splitlines()

    # Truncate if the diff exceeds the maximum line count
    if len(lines) > max_lines:
        truncated_lines = lines[:max_lines]
        truncated_lines.append(f"\n... [TRUNCATED: {len(lines) - max_lines} lines omitted] ...")
        return "\n".join(truncated_lines)

    return "\n".join(lines)


def format_output(review_text: str, output_format: str) -> str:
    """
    Format the review output according to the specified format.

    Args:
        review_text: The raw review text from Claude.
        output_format: The desired output format (text, json, markdown).

    Returns:
        str: The formatted review output.
    """
    # JSON format wraps the review in a structured envelope
    if output_format == "json":
        result = {
            "status": "completed",
            "review": review_text,
            "tool": "claude-code-review",
        }
        return json.dumps(result, indent=2)

    # Markdown format adds a header for PR comment rendering
    if output_format == "markdown":
        return f"## Claude Code Review\n\n{review_text}\n"

    # Plain text format returns the review as-is
    return review_text


def main() -> None:
    """Run the automated code review pipeline step."""
    # Parse command-line arguments
    args = parse_arguments()

    # Initialize settings and logger
    settings = Settings()
    logger = setup_logger("code_review", settings)

    logger.info("Starting automated code review")
    logger.info("Diff file: %s", args.diff_file)
    logger.info("Output format: %s", args.output_format)

    try:
        # Load the diff content from the specified file
        diff_content = load_diff_content(args.diff_file, args.max_diff_lines)
        logger.info("Loaded diff with %d characters", len(diff_content))

        # Initialize the Claude API client
        client = ClaudeAPIClient(settings=settings)

        # Build the review prompt with the diff content
        prompt = f"Please review the following git diff:\n\n```diff\n{diff_content}\n```"

        # Send the review request to Claude
        response = client.send_message(prompt=prompt, system_prompt=CODE_REVIEW_SYSTEM_PROMPT)

        # Format and output the review results
        formatted_output = format_output(response.text, args.output_format)
        print(formatted_output)

        # Log token usage for cost tracking
        logger.info(
            "Review complete (input_tokens=%d, output_tokens=%d)",
            response.usage.input_tokens,
            response.usage.output_tokens,
        )

    except FileNotFoundError as exc:
        logger.error("File error: %s", exc)
        sys.exit(1)
    except APIClientError as exc:
        logger.error("API error during code review: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
