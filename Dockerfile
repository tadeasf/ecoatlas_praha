FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /app

# Copy dependency files first for layer caching
COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --frozen

# Copy application code
COPY ecoatlas_praha/ ecoatlas_praha/
COPY templates/ templates/
COPY static/ static/
COPY alembic/ alembic/
COPY alembic.ini ./

# Create data directory
RUN mkdir -p data

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "ecoatlas_praha.main:app", "--host", "0.0.0.0", "--port", "8000"]
