# Full-Stack FastAPI + React Starter Template

Lean full-stack starter template designed for Demoso and FastAPI Dev Agent (`fda`), featuring Python 3.11+, FastAPI + SQLModel + Alembic, declarative RBAC, and a Vite + React + Tailwind + shadcn/ui + TanStack Router/Query frontend.

## Quick Start

### Backend (Python 3.11+ / `uv`)

```bash
uv sync --python 3.11 --dev
cd backend
uv run bash scripts/prestart.sh
uv run uvicorn app.main:app --reload --port 8000
```

- Health checks: `GET /api/v1/health` (`{"status": "ok"}`) and `GET /api/v1/utils/health-check/` (`true`).
- OpenAPI docs: `http://localhost:8000/docs`.
- Defaults to local SQLite (`sqlite:///./app.db`) when `DATABASE_URL` is unset; automatically normalizes `postgres://` / `postgresql://` to `postgresql+psycopg://` when PostgreSQL is configured.

### Frontend (Bun / Vite)

```bash
cd frontend
bun install
bun run dev
```

- Vite dev server runs on `http://localhost:5173` and proxies `/api/*` to `VITE_API_PROXY_TARGET` (default `http://127.0.0.1:8000`).
- Production build emits static files to `frontend/dist/`.
- Typed API client lives in a single hand-editable file: `frontend/src/lib/api.ts` (native `fetch`, relative `/api/v1/...` base URL, Bearer token auth).

## Seeded Demo Accounts

`init_db()` (called via `scripts/prestart.sh` and FastAPI lifespan) idempotently seeds two accounts for immediate role testing:

| Account | Default Email | Default Password | Roles | Env Overrides |
| --- | --- | --- | --- | --- |
| Admin | `admin@example.com` | `changethis123` | `["superuser"]` | `FIRST_SUPERUSER`, `FIRST_SUPERUSER_PASSWORD` |
| User | `user@example.com` | `userpass123` | `["user"]` | `FIRST_DEMO_USER`, `FIRST_DEMO_USER_PASSWORD` |

## Declarative RBAC Convention

Authorization is code-declared and database-assigned, with **no separate `role` FK table**:

1. **Declare roles & permissions** in [`backend/app/core/permissions.py`](backend/app/core/permissions.py):
   - `Role(StrEnum)` — role codes (`user`, `superuser`, plus any new business roles like `seller`).
   - `Permission(StrEnum)` — granular capability strings (`items:read`, `users:manage`, etc.).
   - `Scope(StrEnum)` — `OWN` (caller's own records) or `ALL` (global access).
   - `ROLE_PERMISSIONS` — explicit capability matrix mapping each `Role` to `{Permission: Scope}`.
   - `scope_for(roles, permission)` — computes the effective scope across all assigned roles (`Scope.ALL` takes precedence over `Scope.OWN`; missing grants fail closed).
2. **Store assignments** in `userrole(user_id, role_code)`:
   - Composite primary key `(user_id, role_code)` with `FK(user_id -> user.id ON DELETE CASCADE)` and no FK to a separate `role` table.
   - Adding a new role in `Role(StrEnum)` requires **zero database migration** and is immediately accepted by Pydantic validation and `GET /api/v1/users/roles`.
   - Unknown role codes in the database fail closed and grant zero permissions.
3. **Enforce on routes** via [`backend/app/api/deps.py`](backend/app/api/deps.py):
   - Unauthenticated / invalid / expired JWTs return `401 Unauthorized` with `WWW-Authenticate: Bearer`.
   - Missing permission or scope mismatch returns `403 Forbidden`.
   - Use `grant: Annotated[AccessGrant, Depends(require_permission(Permission.ITEM_READ))]` for scoped resources: filter queries when `grant.scope is Scope.OWN` and call `grant.check_owner(record.owner_id)` before returning or mutating a record.
   - Use `Depends(require_permission(Permission.USER_MANAGE, all_records=True))` for admin-only global endpoints.

## Verification

```bash
# Backend (Python 3.11)
uv run ruff check backend/app backend/tests
uv run ruff format --check backend/app backend/tests
uv run mypy backend/app
uv run pytest -q

# Frontend
cd frontend && bun install --frozen-lockfile && bun run build
```
