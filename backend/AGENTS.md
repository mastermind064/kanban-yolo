# Backend Context

This directory contains the FastAPI backend for the Project Management MVP.

## Current Scope

- Serve the static Next.js export from `frontend/out` at `/` when it exists.
- Fall back to `backend/static/index.html` only before the frontend has been built.
- Expose `/api/health` for a simple API smoke test.
- Expose MVP auth routes: `/api/login`, `/api/logout`, and `/api/session`.
- Hardcoded MVP credentials are `user` / `password`.
- Use `uv` for dependency management in Docker.

## Structure

- `app/main.py` defines the FastAPI application.
- `static/index.html` is the temporary fallback page.
- `tests/` contains backend tests.
- `pyproject.toml` defines backend dependencies and pytest configuration.

## Commands

- Run tests from this directory: `uv run pytest`
- Run locally from this directory: `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`

## Constraints

- Keep the backend simple and local-first.
- Do not add database or OpenRouter integration until the planned parts that introduce them.
