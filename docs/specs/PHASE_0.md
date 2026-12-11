# Phase 0 — first engineering slice

Traceability: TASK-001–004; REQ-003,004,005,006,010,019,020,021,028,029,031,032,036,037,044. These requirements remain incomplete.

## Run locally
Requires Docker Engine and Compose v2. Copy .env.example to .env. Set unique random POSTGRES_PASSWORD, S3_ACCESS_KEY_ID and S3_SECRET_ACCESS_KEY (hex strings are suitable). Do not commit .env. Run:
```sh
docker compose up --build -d --wait
curl -f http://127.0.0.1:8000/api/v1/health/ready
```
Open http://127.0.0.1:5173. Stop with docker compose down (preserves volumes). All published ports bind to loopback. No production deployment: no TLS, identity, authorization of product data or backup policy. API readiness checks PostgreSQL/Redis only; the web container has an HTTP healthcheck so Compose waits until Vite responds. SeaweedFS 4.57 is the default development S3 service, with a persistent seaweeddata volume, required independent access/secret keys, and an initial redai-attachments bucket. Only S3 port 8333 is bound to loopback; internal management endpoints are not published and the service has a dedicated Compose network. No attachment integration yet. See ADR-0006 for the replacement of the earlier MinIO candidate. The signed S3 smoke check retries until the bucket is ready; Compose alone does not assert S3 readiness. Worker and beat have no domain tasks. No external AI provider is required.

## Local MCP
Disabled by default. Generate an independent 32+ character token (e.g. openssl rand -hex 32); set REDAI_DEV_MCP_ENABLED=true and REDAI_DEV_MCP_TOKEN in .env, recreate api. Connect a local client supporting Streamable HTTP and custom Authorization header to http://127.0.0.1:8000/mcp with Bearer token. The SDK handles initialize/discovery/tool calls. Only get_foundation_info exists; equivalent authenticated REST /api/v1/foundation. No project data, user identity, OAuth discovery or user mutations. The token is not a PAT; it must be removed/replaced by proper scoped authentication before external deployment. Disable or rotate by changing environment and recreating API. No browser token storage. Local host/origin restrictions apply.

## Tests
Backend: cd backend; python -m pip install -e '.[dev]'; ruff check src tests; mypy src; pytest --cov=redai.
Frontend: cd frontend; npm install; npm run build.
CI includes a Compose smoke test with SeaweedFS. scripts/s3_smoke.py checks authenticated object PUT/GET/HEAD/DELETE and anonymous read denial through the public S3 API. It checks API readiness, frontend HTTP, the frontend-to-API proxy, and the default MCP denial. The second CI run reached a healthy API but hit a connection reset before Vite was ready; the web healthcheck and bounded HTTP retries address this startup race. See the latest GitHub Actions run for actual execution evidence.

## Explicit gaps
Dependency ranges and image tags are provisional; generate reviewed lockfiles/digests, audit dependencies/licenses and harden containers. SeaweedFS is the development default; production configuration, versioning, multipart, presigned URL, persistence and backup/restore acceptance tests remain pending. No migrations, backup/restore test, production Compose, full security governance, worker jobs, shadcn registry integration, i18next, accessibility tests, frontend unit/E2E or CI security gates yet. UI is a nonfunctional navigation shell with actual theme/locale toggles and API liveness. Preferences use local storage temporarily. Complete localization and contrast review pending. No mock issue data. CI coverage report is informational; threshold pending meaningful test coverage.
