# Installation

## Prerequisites

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) package manager

## Install

```bash
git clone <repo-url>
cd ecoatlas_praha
uv sync
```

## Run

```bash
uv run python -m ecoatlas_praha.main
```

The app starts at `http://localhost:8000`. On first startup with an empty database, it automatically:

1. Fetches station metadata from CHMU
2. Ingests current hourly air quality measurements
3. Downloads noise zone polygons from IPR Praha ArcGIS API

## Docker

```bash
docker compose up --build
```

The app is available at `http://localhost:8000`.

## Development

```bash
# Format
uv run ruff format .

# Lint with auto-fix
uv run ruff check --fix .

# Run tests
uv run pytest -m "not integration" --cov -q
```
