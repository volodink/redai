# Development plan

## Repository layout
```text
backend/         Python service, modules, migrations
frontend/        React web application
infrastructure/  Compose, images, proxy and operational config
docs/            ADRs, specifications, user/admin/dev/API/MCP/design
tests/           Cross-channel integration, E2E, performance and recovery
scripts/         Reproducible developer and operator utilities
.github/         Workflows and templates
```

Directories initially contain placeholders only. Actual Compose, CI and env examples should land with executable foundation, not fake running configuration.

## First implementation backlog (proposed)
| Task | Requirements | Outcome |
|---|---|---|
| TASK-001 | REQ-003,004,036,037 | Lock compatible toolchain, establish monorepo, typed lint and CI checks |
| TASK-002 | REQ-019,029,044 | Dev Compose with PostgreSQL, Redis, S3, health checks; backup smoke test |
| TASK-003 | REQ-005,006,010,031,032 | Minimal authenticated MCP/REST foundation, default-deny policies and negative tests |
| TASK-004 | REQ-020,021,028 | React shell, i18n, theme tokens and layout prototype |
| TASK-005 | REQ-005,006,010,026,045 | Identity/RBAC vertical slice, audit, token lifecycle |
| TASK-006 | REQ-007,008,009 | Project hierarchy, tracker/status configuration and workflow |
| TASK-007 | REQ-011,022,046 | Issues create/read/update with table, inspector, comments and history |
| TASK-008 | REQ-003,024,040,044,047 | Attachments, basic time, lifecycle and restore drill; dogfood readiness |

## Definition of Done
Requirement/task ID, reviewed domain model and migrations, shared use case, RBAC/field/workflow enforcement, REST and MCP contract where relevant, UI and translations where relevant, audit/events, negative tests and documentation. No mock success claims. CI: strict typing/lint, unit/integration/E2E, migration and protocol tests, >=80% coverage target (exact metric to define), security/license/SBOM and architecture boundaries. Test critical privacy paths regardless of aggregate coverage.

Human owner approves changes to product scope, ADRs, security exceptions and releases. Use GitHub Issues initially; do not migrate to RedAI until dogfood gate is met. Work through reviewable PRs after this baseline. Every implementation task has acceptance evidence and requirement traceability.
