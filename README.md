# AI Annotation Bot

AI-assisted annotation service that suggests labels or spans with a simple review UI and JSON export.

## Features

- Projects, label schemas, items, suggestions, and annotations stored in SQLite.
- OpenAI-compatible LLM suggestions with a safe fallback if no API key is set.
- Minimal single-page UI for managing projects, items, and annotations.
- JSON export for downstream workflows.

## Tech Stack

- FastAPI for the API layer.
- SQLAlchemy (async) with SQLite for storage.
- Pydantic v2 for schemas and validation.
- httpx for LLM HTTP calls.

## Project Layout

- `app/main.py`: FastAPI app and startup hooks.
- `app/routes.py`: API endpoints.
- `app/services.py`: Data access and business logic.
- `app/models.py`: SQLAlchemy models.
- `app/schemas.py`: Pydantic schemas.
- `app/llm.py`: OpenAI-compatible client and suggestion logic.
- `app/static/index.html`: Simple UI.

## Quickstart

Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -U pip
pip install -e .
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The UI is served at `/` and the API is under `/api`.

## Configuration

Environment variables are loaded from `.env`:

- `APP_NAME`: App title.
- `DATABASE_URL`: SQLAlchemy URL. Default is `sqlite+aiosqlite:///./data/annotations.db`.
- `LLM_BASE_URL`: Base URL for OpenAI-compatible API.
- `LLM_API_KEY`: API key. If empty, a fallback suggestion is returned.
- `LLM_MODEL`: Model name.
- `SUGGESTION_TEMPERATURE`, `SUGGESTION_TOP_P`, `SUGGESTION_MAX_TOKENS`: Generation controls.

## API Overview

- `GET /api/health`: Health check.
- `GET /api/projects`: List projects.
- `POST /api/projects`: Create a project.
- `GET /api/projects/{project_id}/schemas`: List schemas.
- `POST /api/projects/{project_id}/schemas`: Create a schema.
- `GET /api/projects/{project_id}/items`: List items.
- `POST /api/projects/{project_id}/items`: Create an item.
- `POST /api/suggestions`: Create an LLM suggestion.
- `GET /api/annotations`: Fetch annotation for an item and schema.
- `PUT /api/annotations`: Upsert annotation.
- `GET /api/export`: Export items and annotations.

## Development

```bash
ruff check .
pytest
```

## License

MIT. See `LICENSE`.
