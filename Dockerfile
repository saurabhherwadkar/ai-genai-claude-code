# Dockerfile for the Claude Invoker application
# Uses a multi-stage build for minimal final image size

# Stage 1: Build dependencies with Poetry
FROM python:3.11-slim AS builder

# Set working directory for the build stage
WORKDIR /app

# Install Poetry for dependency management
RUN pip install --no-cache-dir poetry==1.8.4

# Copy dependency files first for Docker layer caching
COPY pyproject.toml poetry.lock* ./

# Export dependencies to requirements.txt format for pip installation
RUN poetry export -f requirements.txt --output requirements.txt --without-hashes

# Stage 2: Production runtime image
FROM python:3.11-slim AS runtime

# Set working directory for the application
WORKDIR /app

# Copy requirements from the build stage
COPY --from=builder /app/requirements.txt ./

# Install runtime dependencies without dev packages
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application source code
COPY src/ ./src/
COPY examples/ ./examples/

# Set the Python path to include our source directory
ENV PYTHONPATH=/app/src

# Run as a non-root user for security
RUN useradd --create-home appuser
USER appuser

# Default command runs the basic chat example
CMD ["python", "-m", "examples.basic_chat"]
