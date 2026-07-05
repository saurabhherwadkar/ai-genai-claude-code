# Claude Invoker

A Python library for invoking Claude programmatically via the Anthropic API and Claude Code CLI.

## Key Learning Objectives

- Understand how to integrate the Anthropic Python SDK to invoke Claude models programmatically from application code
- Learn agentic loop patterns where Claude iteratively calls tools and processes results until a task is complete
- Practice prompt engineering techniques for code generation, including system prompts, temperature tuning, and max-token management
- Explore tool use (function calling) by defining tool schemas, registering handlers, and letting Claude decide when to invoke them
- Gain hands-on experience with Claude Code CLI subprocess invocation for scripting and automation workflows
- Implement streaming responses to deliver real-time token-by-token output for improved user experience
- Apply Pydantic data models and settings management for type-safe configuration in AI-powered applications
- Design a clean separation between API client, CLI client, and tool registry to support testable and extensible architectures
- Build containerized deployments with Docker for reproducible AI service environments
- Write comprehensive unit tests with mocked LLM responses to validate AI integration code without incurring API costs

---

## End-to-End Flow

```mermaid
graph LR
    A[User Code] --> B{Invocation Method}
    B -->|API Client| C[Anthropic SDK]
    B -->|CLI Client| D[Claude Code CLI Subprocess]
    C --> E[Claude API]
    D --> F[claude --print]
    E --> G[Response]
    F --> G
    G --> H[Parsed Result]
```

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Dependencies](#dependencies)
3. [Deployment](#deployment)
4. [External Configuration](#external-configuration)

---

## Project Structure

```
ai-genai-claude-code/
├── pyproject.toml              # Poetry configuration and dependency definitions
├── .env.example                # Template for environment variable configuration
├── .gitignore                  # Git ignore rules for Python projects
├── Dockerfile                  # Multi-stage Docker build for containerization
├── docker-compose.yml          # Docker Compose orchestration config
├── README.md                   # This file
├── src/
│   └── claude_invoker/
│       ├── __init__.py         # Package exports (ClaudeAPIClient, ClaudeCLIClient, Settings)
│       ├── config.py           # Pydantic Settings for environment-based configuration
│       ├── logger.py           # Centralized logging factory
│       ├── models.py           # Pydantic data models (ChatResponse, ToolCall, CLIResponse)
│       ├── exceptions.py       # Custom exception hierarchy
│       ├── api_client.py       # Anthropic SDK wrapper (messages, streaming, agentic loops)
│       ├── cli_client.py       # Claude Code CLI subprocess wrapper
│       └── tools.py            # Tool registry and example tool handlers
├── examples/
│   ├── basic_chat.py           # Simple single-message exchange
│   ├── streaming.py            # Real-time streaming response
│   ├── tool_use.py             # Agentic loop with custom tools
│   └── cli_invoke.py           # Claude Code CLI subprocess invocation
└── tests/
    ├── __init__.py
    ├── test_config.py          # Settings and configuration tests
    ├── test_models.py          # Data model tests
    ├── test_tools.py           # Tool registry and handler tests
    ├── test_api_client.py      # API client tests (mocked)
    └── test_cli_client.py      # CLI client tests (mocked)
```

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `anthropic` | Official Anthropic Python SDK for Claude API access |
| `pydantic` | Data validation and typed models |
| `pydantic-settings` | Environment-based configuration management |
| `python-dotenv` | Load environment variables from .env files |

**Dev Dependencies:**

| Package | Purpose |
|---------|---------|
| `pytest` | Test framework |
| `pytest-asyncio` | Async test support |
| `pytest-cov` | Test coverage reporting |
| `ruff` | Linting and formatting |

---

## Deployment

### Prerequisites

- Python 3.12+
- [Poetry](https://python-poetry.org/docs/#installation) installed
- An Anthropic API key (from [console.anthropic.com](https://console.anthropic.com/))
- (Optional) Claude Code CLI installed (`npm install -g @anthropic-ai/claude-code`)

### Local Development Setup

```bash
# 1. Clone the repository
git clone <repo-url>
cd ai-genai-claude-code

# 2. Install dependencies with Poetry
poetry install

# 3. Copy the environment template and configure your API key
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=your-key-here

# 4. Run the tests
poetry run pytest --cov=claude_invoker

# 5. Run an example
poetry run python examples/basic_chat.py
```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up --build

# Or build manually
docker build -t claude-invoker .
docker run --env-file .env claude-invoker
```

### Running Examples

```bash
# Basic single-message chat
poetry run python examples/basic_chat.py

# Streaming response (real-time token output)
poetry run python examples/streaming.py

# Agentic loop with tool use (calculator + time tools)
poetry run python examples/tool_use.py

# Claude Code CLI subprocess invocation
poetry run python examples/cli_invoke.py
```

---

## External Configuration

All configuration is managed via environment variables, loaded from a `.env` file at the project root.

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Your Anthropic API key | (required) |
| `CLAUDE_MODEL` | Claude model identifier | `claude-sonnet-4-6` |
| `CLAUDE_MAX_TOKENS` | Maximum response tokens | `16000` |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARN, ERROR) | `INFO` |
| `CLAUDE_CLI_PATH` | Path to the Claude Code CLI binary | `claude` |

See `.env.example` for the template with all available variables documented.
