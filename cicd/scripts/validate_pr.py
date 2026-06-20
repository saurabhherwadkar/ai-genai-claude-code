"""
Pull request validation script for CI/CD pipelines.

Validates PR title, description, and commit messages against
configurable quality standards using Claude for natural language analysis.

Usage:
    python cicd/scripts/validate_pr.py --title <title> --description <description> [--commits-file <path>]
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

# System prompt instructing Claude to validate PR metadata quality
PR_VALIDATION_SYSTEM_PROMPT = """You are a PR quality checker in a CI/CD pipeline.
Evaluate the provided pull request title, description, and commit messages.

Check for:
1. **Title Quality** - Is it concise (<70 chars), descriptive, and follows conventional commits format?
2. **Description Completeness** - Does it explain what changed and why?
3. **Commit Messages** - Are they meaningful and not generic ("fix", "update", "wip")?
4. **Test Plan** - Is there a mention of testing or verification?

Output your evaluation as JSON:
{
  "passed": true/false,
  "score": 0-100,
  "issues": [
    {"category": "title", "message": "Title exceeds 70 characters", "severity": "warning"}
  ],
  "suggestions": ["Add a test plan section to the description"]
}

Be lenient on minor style issues (severity: "info") but strict on missing context (severity: "error")."""


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments for the PR validation script.

    Returns:
        argparse.Namespace: Parsed arguments containing PR metadata.
    """
    parser = argparse.ArgumentParser(description="Validate PR quality using Claude")
    parser.add_argument(
        "--title",
        type=str,
        required=True,
        help="The pull request title to validate",
    )
    parser.add_argument(
        "--description",
        type=str,
        default="",
        help="The pull request description/body to validate",
    )
    parser.add_argument(
        "--commits-file",
        type=str,
        default="",
        help="Optional path to a file containing commit messages (one per line)",
    )
    parser.add_argument(
        "--min-score",
        type=int,
        default=60,
        help="Minimum quality score to pass (default: 60)",
    )
    return parser.parse_args()


def load_commit_messages(commits_file: str) -> str:
    """
    Load commit messages from a file.

    Args:
        commits_file: Path to the file containing commit messages.

    Returns:
        str: The commit messages joined by newlines, or empty string if no file.
    """
    # Return empty if no commits file specified
    if not commits_file:
        return ""

    # Read the commits file
    path = Path(commits_file)
    if not path.exists():
        return ""

    return path.read_text(encoding="utf-8")


def check_score_threshold(response_text: str, min_score: int) -> bool:
    """
    Check whether the PR validation score meets the minimum threshold.

    Args:
        response_text: The JSON response from Claude.
        min_score: The minimum acceptable score.

    Returns:
        bool: True if the score meets or exceeds the threshold.
    """
    try:
        # Parse the JSON response
        results = json.loads(response_text)
        score = results.get("score", 0)
        return score >= min_score
    except (json.JSONDecodeError, TypeError):
        # Cannot parse response, treat as failing
        return False


def main() -> None:
    """Run the PR validation pipeline step."""
    # Parse command-line arguments
    args = parse_arguments()

    # Initialize settings and logger
    settings = Settings()
    logger = setup_logger("validate_pr", settings)

    logger.info("Starting PR validation")
    logger.info("PR title: %s", args.title)

    try:
        # Initialize the Claude API client
        client = ClaudeAPIClient(settings=settings)

        # Load commit messages if a file is provided
        commit_messages = load_commit_messages(args.commits_file)

        # Build the validation prompt with all PR metadata
        prompt_parts = [
            f"**PR Title:** {args.title}",
            f"\n**PR Description:**\n{args.description}" if args.description else "\n**PR Description:** (empty)",
        ]

        # Include commit messages if available
        if commit_messages:
            prompt_parts.append(f"\n**Commit Messages:**\n{commit_messages}")

        prompt = "Validate the following pull request:\n\n" + "\n".join(prompt_parts)

        # Send the validation request to Claude
        response = client.send_message(prompt=prompt, system_prompt=PR_VALIDATION_SYSTEM_PROMPT)

        # Output the results
        print(response.text)

        # Check the score against the threshold
        if not check_score_threshold(response.text, args.min_score):
            logger.warning("PR validation score below threshold (%d)", args.min_score)
            sys.exit(2)

        logger.info("PR validation passed")

    except APIClientError as exc:
        logger.error("API error during PR validation: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
