FROM python:3.12-slim AS builder

WORKDIR /app

# Install uv for fast dependency resolution
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy project files
COPY pyproject.toml uv.lock ./

# Install dependencies in a venv
RUN uv sync --frozen --no-editable

# --- Runtime stage ---
FROM python:3.12-slim AS runtime

WORKDIR /app

# Create non-root user
RUN groupadd -r reviewer && useradd -r -g reviewer reviewer

# Copy installed packages from builder
COPY --from=builder /app/.venv /app/.venv

# Copy source code
COPY src/ ./src/
COPY task/ ./task/
COPY skills/ ./skills/
COPY knowledge/ ./knowledge/
COPY scripts/ ./scripts/
COPY pyproject.toml ./

# Set environment
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV TARGET_DIR=/app/task

USER reviewer

# Default: run code review on /app/task
ENTRYPOINT ["python", "-m", "my_first_crew.main"]
