# Backend

FastAPI + SQLModel + Alembic backend targeting Python 3.11+.

## Local Development

```bash
uv sync --python 3.11 --dev
cd backend
uv run bash scripts/prestart.sh
uv run uvicorn app.main:app --reload --port 8000
```

## Verification

```bash
uv run ruff check app tests
uv run ruff format --check app tests
uv run mypy app
uv run pytest -q
```

## Adding a New Role

1. Add a lowercase member to `Role(StrEnum)` and its explicit grants to `ROLE_PERMISSIONS` in `app/core/permissions.py`.
2. Protect routes with `require_permission(Permission.<CAPABILITY>)` and `AccessGrant.check_owner(...)` (or `all_records=True` for global actions).
3. No `role` lookup table migration is required—`userrole.role_code` stores role codes directly and validates against `Role(StrEnum)`.
