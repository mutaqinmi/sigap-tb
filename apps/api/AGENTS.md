## Overview

This was backend application for Sigap-TB built using FastAPI.

## Runtime and dependency management:

- Use Python `3.14` (`.python-version`) and `uv`; dependencies are declared in `pyproject.toml` and pinned in `uv.lock`.
- Install/sync from `apps/api/` with `uv sync --frozen`.
- Run the API locally with `uv run fastapi run app/main.py --host 0.0.0.0 --port 8000`.
- The Docker image uses `uv sync --frozen --no-dev`; preserve the lockfile when changing dependencies.

## Terms

### Layout:

- `app/main.py` is the FastAPI entry point.
- `app/routes/` holds HTTP route modules; `app/core/` holds shared logic, including authentication and the agent implementation.

### Constraints and config:

- `pyproject.toml` sets `requires-python = ">=3.14"` and `tool.uv.package = false`.
- There are no configured lint or test scripts and no API test files in the current tree; do not assume a pytest command.
- The Compose build receives `DATABASE_URL` and root `.env` values; keep secrets in `.env`, not source.
