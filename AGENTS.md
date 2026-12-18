# SIGAP-TB (Sistem Integrasi Logistik Spesimen dan Pendampingan Pasien TBC)
## Overview

Sigap-TB was an agentic AI system with Human-In-The-Loop (HITL) application for specimens logistic orchestration and medical support for Tuberculosis treatment adherence.

## Tech Stack

This project was following monorepo/monolith architecture that orchestrated by Docker Compose (`docker-compose.yaml`). The detail of architecture is specified below:
- Frontend application as `apps/web` (or called as web) built with SvelteKit that run with Bun; For more, see `apps/web/AGENTS.md`.
- Backend application as `apps/api` (or called as api) built with Python 3.14 FastAPI that run with uv; For more, see `apps/api/AGENTS.md`.
- Database using PostgreSQL as Docker image inside Docker Compose with latest tag.

## Terms

### Global commands

This command was reffered to orchestration, not single each application.
- `docker compose up --build` builds and starts the stack; `.env` must provide `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`.
- `docker compose down` stops the stack; the `pgdata` named volume persists database data.

### Cross-app conventions

- Work in the relevant app directory and use that app's package manager and lockfile (`uv.lock` or `bun.lock`); no root-level install, lint, or test scripts exist.
- Copy `.env.example` to `.env` for local secrets/configuration; `.env` files are git-ignored.
- Compose exposes the web service on host port `3000`; API and database are internal services, and the web container reaches the API at `http://api:8000`.

### Do's and Don'ts

#### Do's

- Follow the project architecture conventions.

#### Don'ts

- **Don'ts** push to GitHub by yourself. Do it by the developer itself.
