# Technology stack

## Selected
| Layer | Choice |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, shadcn/ui, Tailwind CSS |
| Database | PostgreSQL |
| Object storage | S3-compatible; SeaweedFS development default (ADR-0006) |
| Queue/scheduler | Redis, Celery, Celery Beat |
| Model connectivity | Optional existing gateway, LiteLLM-compatible |
| Deployment | Docker Compose |
| Source control | GitHub monorepo |
| License | GNU AGPL v3 |

## Proposed implementation choices (validate before locking versions)
- Backend: SQLAlchemy 2, Alembic, Pydantic, official Python MCP SDK with Streamable HTTP, PostgreSQL FTS + pgvector.
- Frontend: TypeScript, Vite, React Router, TanStack Query/Table, Zustand, React Hook Form/Zod, dnd-kit, Lucide, Recharts, i18next, Tiptap (Markdown round-trip spike).
- Docs: MkDocs Material; OpenAPI/JSON Schema; generated llms.txt and llms-full.txt.
- Quality: Ruff, mypy, pytest, ESLint, Prettier, Vitest, Playwright, Testcontainers, Locust, Import Linter, security and license scanning, CycloneDX SBOM, GitHub Actions.
- Operations: Prometheus, OpenTelemetry, structured logs; pgBackRest candidate for PITR; reverse proxy not selected.
- Storage/provider images, version pins and licenses require dependency compatibility and security review. No installation or dependency versions implied by this document.
