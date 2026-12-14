# RedAI

**Open-source, self-hosted project and issue management for people and AI clients.**

RedAI is a standalone application inspired by Redmine's depth and modern Jira-like interaction patterns. It is not a Redmine plugin, a Jira plugin, or a hosted AI service. MCP and REST are first-class interfaces from day zero.

> Status: Phase 1 identity and access catalog slices. Local login, user administration, groups and project role templates; no project or issue workflows yet. Capacity, security and recovery targets are not verified claims.

## Start here

- [Product vision](PRODUCT.md) · [MVP scope](MVP.md) · [Roadmap](ROADMAP.md)
- [Architecture](ARCHITECTURE.md) · [Stack](TECH_STACK.md) · [Data model](DATA_MODEL.md)
- [MCP](MCP.md) · [Security](SECURITY.md) · [Design system](DESIGN_SYSTEM.md)
- [Machine-readable requirements](REQUIREMENTS.yaml) · [Development plan](DEVELOPMENT_PLAN.md)
- [Architecture decisions](docs/adr/README.md) · [Open decisions](docs/OPEN_DECISIONS.md)
- [Agent instructions](AGENTS.md) · [Contributing](CONTRIBUTING.md)

## Principles

Self-hosting, complete open source, secure-by-default access, configurable workflows and fields, shared business logic, and optional AI providers. Core workflows must work without an external model.

Planned stack: Python/FastAPI, React/TypeScript, PostgreSQL, S3-compatible storage, Redis/Celery, optional LiteLLM-compatible gateway; Docker Compose.

License: [GNU AGPL v3](LICENSE). Product name and logo are working branding; clearance is pending.

## Development

See [Phase 0 setup and limitations](docs/specs/PHASE_0.md). See also [local identity](docs/specs/LOCAL_IDENTITY.md) [user administration](docs/specs/USER_ADMIN.md), [groups and role templates](docs/specs/ACCESS_CATALOG.md) and [protected demo deployment](docs/specs/DEMO_DEPLOYMENT.md). No production readiness claim.
