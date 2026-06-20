"""
Automated documentation generation script for CI/CD pipelines.

Sends changed source files to Claude and generates or updates
documentation including API references, function descriptions,
and usage examples.

Usage:
    python cicd/scripts/generate_docs.py --changed-files <file1> <file2> [--output-dir docs/]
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

# System prompt instructing Claude to generate documentation
DOCS_GENERATION_SYSTEM_PROMPT = """You are a technical documentation writer in a CI/CD pipeline.
Generate clear, concise documentation for the provided source code.

Your documentation should include:
1. **Module Overview** - Brief description of the module's purpose.
2. **Public API** - Document all public classes, functions, and their parameters.
3. **Usage Examples** - Provide short, practical code examples.
4. **Return Values** - Describe what each function returns.

Output the documentation in Markdown format suitable for a docs/ directory.
Use proper Markdown headings, code blocks, and formatting."""


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments for the documentation generation script.

    Returns:
        argparse.Namespace: Parsed arguments containing changed_files and output_dir.
    """
    parser = argparse.ArgumentParser(description="Generate documentation for changed files using Claude")
    parser.add_argument(
        "--changed-files",
        nargs="+",
        required=True,
        help="List of changed source files to generate documentation for",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="docs/generated",
        help="Directory to write generated documentation (default: docs/generated)",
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


def generate_output_filename(source_file: str) -> str:
    """
    Generate a documentation filename from the source file path.

    Args:
        source_file: The original source file path.

    Returns:
        str: A Markdown filename derived from the source file name.
    """
    # Convert the source file stem to a markdown documentation filename
    source_path = Path(source_file)
    return f"{source_path.stem}.md"


def main() -> None:
    """Run the automated documentation generation pipeline step."""
    # Parse command-line arguments
    args = parse_arguments()

    # Initialize settings and logger
    settings = Settings()
    logger = setup_logger("generate_docs", settings)

    logger.info("Starting documentation generation for %d files", len(args.changed_files))

    # Create the output directory if it does not exist
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Initialize the Claude API client
        client = ClaudeAPIClient(settings=settings)

        # Process each changed file individually
        for source_file in args.changed_files:
            logger.info("Generating documentation for: %s", source_file)

            # Read the source file content
            source_content = read_source_file(source_file)

            # Build the documentation prompt
            prompt = (
                f"Generate documentation for the following file ({source_file}):\n\n"
                f"```python\n{source_content}\n```"
            )

            # Send the documentation request to Claude
            response = client.send_message(prompt=prompt, system_prompt=DOCS_GENERATION_SYSTEM_PROMPT)

            # Write the generated documentation to the output directory
            output_filename = generate_output_filename(source_file)
            output_path = output_dir / output_filename
            output_path.write_text(response.text, encoding="utf-8")

            logger.info("Documentation written to: %s", output_path)

        logger.info("Documentation generation complete")

    except FileNotFoundError as exc:
        logger.error("File error: %s", exc)
        sys.exit(1)
    except APIClientError as exc:
        logger.error("API error during documentation generation: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
