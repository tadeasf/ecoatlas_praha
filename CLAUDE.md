# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

EcoAtlas Praha — a Python project (early stage). Entry point: `ecoatlas_praha/main.py`.

## Environment

- **Python**: 3.14 (pinned in `.python-version`)
- **Package manager**: [uv](https://docs.astral.sh/uv/)
- **Linter/Formatter**: ruff (via uv)
- **Testing**: pytest (via uv)

## Common Commands

```bash
# Install dependencies
uv sync

# Run the project
uv run python -m ecoatlas_praha.main

# Format code
uv run ruff format .

# Lint (with auto-fix)
uv run ruff check --fix .

# Run tests (excluding integration)
uv run pytest -m "not integration" --cov -q

# Run a single test file
uv run pytest tests/test_foo.py -v

# Run a single test
uv run pytest tests/test_foo.py::test_bar -v
```

## Task Completion Checklist

After every task, run in order:
1. `uv run ruff format .`
2. `uv run ruff check --fix .`
3. `uv run pytest -m "not integration" --cov -q`
4. If a new feature was added, update docs and README.

## Code Style Rules

- **Imports**: always at top of file, one per line, grouped: stdlib → third-party → local, sorted alphabetically within groups.
- **Type annotations**: required on all function signatures (params + return). Use `-> None` for void functions.
- **Docstrings**: Google format.
- **Error handling**: no `except: pass` — always handle or log explicitly.
- **Pattern matching**: prefer `match/case` over chains of `if/elif/else` when comparing a variable against literal values.
- **Function design**: single responsibility, 20–50 lines. Long functions must be decomposed into a main function calling `_helper()` private functions defined above it.
- **Line length**: 100 characters max.
- **Naming**: `snake_case` functions/variables, `PascalCase` classes, `UPPER_CASE` constants.
- **Scripts over notebooks** for production workflows. Notebooks OK for EDA/visualization/prototyping.
- **SQL queries**: extract to `.sql` files in a `queries/` subdirectory with header comments.

## File Structure Convention

Every script follows:
1. Imports (grouped)
2. Configuration
3. Function definitions
4. `if __name__ == "__main__": sys.exit(main())`
