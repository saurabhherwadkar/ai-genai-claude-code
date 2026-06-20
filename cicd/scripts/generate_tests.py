"""
Automated test generation script for CI/CD pipelines.

Sends changed source files to Claude and generates unit test
files that cover the new or modified code paths.

Usage:
    python cicd/scripts/generate_tests.py --changed-files <file1> <file2> [--output-dir tests/generated/]
"""

import argparse
import sys
from pathlib import Path

# Add the src directory to the Python path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))

from claude_invoker.api_client import ClaudeAPIClient
from claude_invoker.config import Settings
from claude_invoker.exceptions import APIClientError
from claude_invoker.logger import setup_logger

# System prompt instructing Claude to generate unit tests
TEST_GENERATION_SYSTEM_PROMPT = """You are a test engineer in a CI/CD pipeline.
Generate comprehensive unit tests for the provided source code.

Your tests should:
1. Cover all public functions and methods.
2. Include happy path tests and edge case tests.
3. Test error conditions and boundary values.
4. Use pytest as the test framework.
5. Use mocking for external dependencies (unittest.mock).
6. Have descriptive test method names indicating the scenario.
7. Include appropriate assertions and type hints.

Output ONLY the Python test code, no explanations. The file should be immediately runnable with pytest.
Include the necessary imports at the top of the file."""


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments for the test generation script.

    Returns:
        argparse.Namespace: Parsed arguments containing changed_files and output_dir.
    """
    parser = argparse.ArgumentParser(description="Generate unit tests for changed files using Claude")
    parser.add_argument(
        "--changed-files",
        nargs="+",
        required=True,
        help="List of changed source files to generate tests for",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="tests/generated",
        help="Directory to write generated test files (default: tests/generated)",
    )
    return parser.parse_args()


def read_source_file(file_path: str) -> str:
    """
    Read the contents of a source file.

    Args:
        file_path: Path to the source file to read.

    Returns:
        str: The file contents as a string.

    Raises:
        FileNotFoundError: If the specified file does not exist.
    """
    # Resolve the path and verify the file exists
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    return path.read_text(encoding="utf-8")


def generate_test_filename(source_file: str) -> str:
    """
    Generate a test filename from the source file path.

    Args:
        source_file: The original source file path.

    Returns:
        str: A test filename following the test_<module>.py convention.
    """
    # Derive the test filename from the source file stem
    source_path = Path(source_file)
    return f"test_{source_path.stem}.py"


def main() -> None:
    """Run the automated test generation pipeline step."""
    # Parse command-line arguments
    args = parse_arguments()

    # Initialize settings and logger
    settings = Settings()
    logger = setup_logger("generate_tests", settings)

    logger.info("Starting test generation for %d files", len(args.changed_files))

    # Create the output directory if it does not exist
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Initialize the Claude API client
        client = ClaudeAPIClient(settings=settings)

        # Process each changed file individually
        for source_file in args.changed_files:
            logger.info("Generating tests for: %s", source_file)

            # Read the source file content
            source_content = read_source_file(source_file)

            # Build the test generation prompt
            prompt = (
                f"Generate comprehensive pytest unit tests for the following file ({source_file}):\n\n"
                f"```python\n{source_content}\n```"
            )

            # Send the test generation request to Claude
            response = client.send_message(prompt=prompt, system_prompt=TEST_GENERATION_SYSTEM_PROMPT)

            # Write the generated tests to the output directory
            test_filename = generate_test_filename(source_file)
            output_path = output_dir / test_filename
            output_path.write_text(response.text, encoding="utf-8")

            logger.info("Tests written to: %s", output_path)

        logger.info("Test generation complete")

    except FileNotFoundError as exc:
        logger.error("File error: %s", exc)
        sys.exit(1)
    except APIClientError as exc:
        logger.error("API error during test generation: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
