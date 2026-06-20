"""
Automated security analysis script for CI/CD pipelines.

Sends source code or diffs to Claude for security vulnerability
detection, outputting findings with severity ratings and
remediation suggestions.

Usage:
    python cicd/scripts/security_scan.py --diff-file <path> [--fail-on-high]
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

# System prompt instructing Claude to perform security analysis
SECURITY_SCAN_SYSTEM_PROMPT = """You are a security analyst reviewing code changes in a CI/CD pipeline.
Analyze the provided code diff for security vulnerabilities.

For each finding, provide:
1. **Severity**: CRITICAL, HIGH, MEDIUM, or LOW
2. **Category**: The type of vulnerability (e.g., injection, XSS, authentication, secrets exposure)
3. **Location**: The file and approximate line numbers
4. **Description**: What the vulnerability is and why it matters
5. **Remediation**: How to fix the issue

Output your findings as a JSON array with the following structure:
{
  "findings": [
    {
      "severity": "HIGH",
      "category": "SQL Injection",
      "location": "src/db.py:42",
      "description": "User input is concatenated directly into SQL query",
      "remediation": "Use parameterized queries instead of string concatenation"
    }
  ],
  "summary": "Brief overall assessment"
}

If no security issues are found, return an empty findings array with a positive summary."""


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments for the security scan script.

    Returns:
        argparse.Namespace: Parsed arguments containing diff_file and fail_on_high flag.
    """
    parser = argparse.ArgumentParser(description="Run Claude-powered security analysis on code changes")
    parser.add_argument(
        "--diff-file",
        type=str,
        required=True,
        help="Path to the file containing the git diff to analyze",
    )
    parser.add_argument(
        "--fail-on-high",
        action="store_true",
        default=False,
        help="Exit with non-zero status if HIGH or CRITICAL findings are detected",
    )
    parser.add_argument(
        "--output-file",
        type=str,
        default="",
        help="Optional path to write the JSON results to a file",
    )
    return parser.parse_args()


def load_diff_content(diff_file_path: str) -> str:
    """
    Load the git diff content from a file.

    Args:
        diff_file_path: Path to the diff file.

    Returns:
        str: The diff content as a string.

    Raises:
        FileNotFoundError: If the diff file does not exist.
    """
    # Read the diff file content
    diff_path = Path(diff_file_path)
    if not diff_path.exists():
        raise FileNotFoundError(f"Diff file not found: {diff_file_path}")

    return diff_path.read_text(encoding="utf-8")


def has_high_severity_findings(findings_json: str) -> bool:
    """
    Check whether the security scan results contain HIGH or CRITICAL findings.

    Args:
        findings_json: The JSON string response from Claude.

    Returns:
        bool: True if HIGH or CRITICAL severity findings exist.
    """
    try:
        # Parse the JSON response from Claude
        results = json.loads(findings_json)
        findings = results.get("findings", [])

        # Check each finding for high-severity ratings
        for finding in findings:
            severity = finding.get("severity", "").upper()
            if severity in ("HIGH", "CRITICAL"):
                return True

        return False
    except (json.JSONDecodeError, TypeError):
        # If response is not valid JSON, cannot determine severity
        return False


def main() -> None:
    """Run the automated security scan pipeline step."""
    # Parse command-line arguments
    args = parse_arguments()

    # Initialize settings and logger
    settings = Settings()
    logger = setup_logger("security_scan", settings)

    logger.info("Starting security scan")
    logger.info("Diff file: %s", args.diff_file)
    logger.info("Fail on high severity: %s", args.fail_on_high)

    try:
        # Load the diff content from the specified file
        diff_content = load_diff_content(args.diff_file)
        logger.info("Loaded diff with %d characters", len(diff_content))

        # Initialize the Claude API client
        client = ClaudeAPIClient(settings=settings)

        # Build the security analysis prompt
        prompt = f"Analyze the following code changes for security vulnerabilities:\n\n```diff\n{diff_content}\n```"

        # Send the security analysis request to Claude
        response = client.send_message(prompt=prompt, system_prompt=SECURITY_SCAN_SYSTEM_PROMPT)

        # Output the results
        print(response.text)

        # Write results to file if specified
        if args.output_file:
            output_path = Path(args.output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(response.text, encoding="utf-8")
            logger.info("Results written to: %s", args.output_file)

        # Check for high severity findings and exit with error if configured
        if args.fail_on_high and has_high_severity_findings(response.text):
            logger.error("HIGH or CRITICAL security findings detected - failing pipeline")
            sys.exit(2)

        logger.info("Security scan complete")

    except FileNotFoundError as exc:
        logger.error("File error: %s", exc)
        sys.exit(1)
    except APIClientError as exc:
        logger.error("API error during security scan: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
