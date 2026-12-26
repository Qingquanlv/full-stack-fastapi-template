# Frontend

Vite + React + TypeScript + Tailwind CSS + shadcn/ui + TanStack Router & Query frontend.

## Quick Start

```bash
bun install
bun run dev
```

Vite serves on `http://localhost:5173` and proxies `/api/*` to `VITE_API_PROXY_TARGET` (default `http://127.0.0.1:8000`).

## Build

```bash
bun install --frozen-lockfile
bun run build
```

Static assets are emitted to `frontend/dist/`.

## API Client

API calls live in [`src/lib/api.ts`](src/lib/api.ts) using native `fetch` against relative `/api/v1/...` paths (override with `VITE_API_URL` if needed).
