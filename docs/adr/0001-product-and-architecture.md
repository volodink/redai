# ADR-0001: Standalone modular monolith

Status: accepted direction. Requirements: REQ-001–004, REQ-030.

Context: RedAI is an independent functional Redmine alternative, not a plugin. Self-hosted MVP needs a simple operational footprint and consistent domain rules.
Decision: modular monolith in Python/FastAPI + React, PostgreSQL and S3-compatible attachment storage. Shared domain/application services. No Redmine migration or API compatibility.
Consequences: one deployment/codebase with enforceable module boundaries. Independent scaling of workers is possible; microservices and HA not initial requirements. Detailed boundaries and schema remain proposed.
