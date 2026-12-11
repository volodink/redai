# Architecture

## Accepted direction
Modular monolith, Python/FastAPI backend, React frontend, PostgreSQL, S3 attachments, Redis/Celery, optional model gateway, Docker Compose. UI, REST, MCP and background jobs call the same application use cases. Keep clear module ownership instead of premature microservices.

```mermaid
flowchart TD
 UI[React UI] --> API[REST API]
 MCP[External MCP clients] --> MT[MCP transport]
 API --> CORE[Application services and policy checks]
 MT --> CORE
 W[Celery workers] --> CORE
 CORE --> DB[(PostgreSQL)]
 CORE --> S3[(S3-compatible storage)]
 CORE --> O[Domain events / outbox]
 O --> R[(Redis)]
 R --> W
 W --> GW[Optional AI gateway]
 W --> IDX[Search indexing]
 IDX --> DB
 W --> EXT[SMTP / webhooks / SCM]
```

## Proposed boundaries
identity/access; projects; workflow; issues; custom fields; attachments; collaboration; time/planning; views; notifications; integrations; search; AI governance; audit; lifecycle; admin/ops. Domain and application code must not depend on REST/MCP/UI transport. Each module owns its migrations/data access through explicit contracts; cross-module writes use application services.

A mutation resolves principal, credential scopes, project and object permissions, field rules, workflow and client policy, then performs a transactional write with history and durable events. Proposed transactional outbox: publish after commit with retry and idempotent handlers. Workers re-check relevant permissions for user-initiated operations; distinguish service actions from users.

Search: PostgreSQL FTS and proposed pgvector; asynchronous indexing and permission-aware query, result shaping and retrieval. Embedding and model calls must obey external-data policies. Never trust an index or cache as an authorization oracle.

Attachments: DB metadata and S3 objects; staged upload, validation/scanning and authorized download; proposed short-lived presigned URLs only after access checks and lifecycle validation.

## Operational design
Separate API, frontend, worker and scheduler processes in Compose. External managed stores supported. Health/readiness, metrics/traces, backup/restore and migration procedures. No HA promise. Proposed pooling, bounded pagination, virtualization, bulk jobs and careful RBAC query optimization. Performance targets in REQ-043 require workload definition and testing.

## Interfaces
Versioned REST/OpenAPI and MCP schemas; stable identifiers independent of UI locale. Standard error codes, optimistic concurrency and idempotency strategy to be specified. No channel-specific bypasses.
