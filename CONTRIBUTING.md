# Contributing

Thanks for helping improve AI Annotation Bot.

## Development Setup

1. Create and activate a virtual environment.
2. Install dependencies.
3. Copy `.env.example` to `.env`.

## Run Locally

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Lint

```bash
ruff check .
```

## Tests

```bash
pytest
```

## Pull Requests

- Keep changes focused and describe the motivation.
- Add or update tests when behavior changes.
- Run lint and tests before submitting.
