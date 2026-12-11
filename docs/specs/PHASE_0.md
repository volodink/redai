# Phase 0 — first engineering slice

Traceability: TASK-001–004; REQ-003,004,005,006,010,019,020,021,028,029,031,032,036,037,044. These requirements remain incomplete.

## Run locally
Requires Docker Engine and Compose v2. Copy .env.example to .env. Set a unique random POSTGRES_PASSWORD (hex strings are suitable). Do not commit .env. Run:
```sh
docker compose up --build -d --wait
curl -f http://127.0.0.1:8000/api/v1/health/ready
```
Open http://127.0.0.1:5173. Stop with docker compose down (preserves volumes). All published ports bind to loopback. No production deployment: no TLS, identity, authorization of product data or backup policy. API readiness checks PostgreSQL/Redis only; the web container has an HTTP healthcheck so Compose waits until Vite responds. S3 is an opt-in Compose profile, not started by default. To try it locally, set S3_ROOT_USER, S3_ROOT_PASSWORD and a reachable S3_DEV_IMAGE compatible with the MinIO command, then run docker compose --profile s3 up -d s3. The first CI attempt could not pull quay.io/minio/minio:latest (HTTP 401); S3 runtime and image selection remain unverified. No bucket or attachment implementation. Worker and beat have no domain tasks. No external AI provider is required.

## Local MCP
Disabled by default. Generate an independent 32+ character token (e.g. openssl rand -hex 32); set REDAI_DEV_MCP_ENABLED=true and REDAI_DEV_MCP_TOKEN in .env, recreate api. Connect a local client supporting Streamable HTTP and custom Authorization header to http://127.0.0.1:8000/mcp with Bearer token. The SDK handles initialize/discovery/tool calls. Only get_foundation_info exists; equivalent authenticated REST /api/v1/foundation. No project data, user identity, OAuth discovery or user mutations. The token is not a PAT; it must be removed/replaced by proper scoped authentication before external deployment. Disable or rotate by changing environment and recreating API. No browser token storage. Local host/origin restrictions apply.

## Tests
Backend: cd backend; python -m pip install -e '.[dev]'; ruff check src tests; mypy src; pytest --cov=redai.
Frontend: cd frontend; npm install; npm run build.
CI includes a core Compose smoke test (S3 profile excluded until a reachable reviewed image is selected). It checks API readiness, frontend HTTP, the frontend-to-API proxy, and the default MCP denial. The second CI run reached a healthy API but hit a connection reset before Vite was ready; the web healthcheck and bounded HTTP retries address this startup race. See the latest GitHub Actions run for actual execution evidence.

## Explicit gaps
Dependency ranges and image tags are provisional; generate reviewed lockfiles/digests, audit dependencies/licenses and harden containers. S3 image is a local candidate only. No migrations, backup/restore test, production Compose, full security governance, worker jobs, shadcn registry integration, i18next, accessibility tests, frontend unit/E2E or CI security gates yet. UI is a nonfunctional navigation shell with actual theme/locale toggles and API liveness. Preferences use local storage temporarily. Complete localization and contrast review pending. No mock issue data. CI coverage report is informational; threshold pending meaningful test coverage.
