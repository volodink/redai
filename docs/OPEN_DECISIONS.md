# Open decisions and validation backlog

The discovery baseline selects product capabilities; implementation details here are proposals, not binding decisions.

| Area | To resolve |
|---|---|
| Brand | Naming collision/trademark/domain checks, final logo and asset licenses; RedAI working name |
| Stack | Runtime/dependency versions and AGPL compatibility; reverse proxy, production S3 configuration/compatibility, backup tooling, MCP SDK/protocol/auth details |
| Identity | LDAP mapping, role inheritance conflict semantics, OAuth2 flows/client registration, local recovery, TOTP enrollment |
| Data | UUIDv7/alias scheme, custom-field storage/indexes, filter AST, issue concurrency, status progress and shared version semantics |
| Governance | Critical action catalog, approval expiry/binding, classification levels and external model policy defaults |
| Lifecycle | Retention duration (30 days proposed), archive semantics, purge and backup erasure policy |
| Search | Supported attachment types, extraction/scanning tools, ranking/embedding refresh, permissions and performance validation |
| Integration | Provider webhook signature, identity mapping, branch/commit/PR linking contracts and event retention |
| UX | Full semantic tokens and contrast testing, typography, editor Markdown round-trip, responsive details and exact dashboard widgets |
| Scale | Benchmark dataset, traffic mix, latency targets, resource sizing and acceptance workload; RPO/RTO drill |
| Delivery | Exact phase dependencies, coverage metric, CI tooling, release versioning and security disclosure process |

Preliminary decisions: transactional outbox, default-deny policy, stable project aliases, server-side user preferences, per-user themes, optional glow and short-lived presigned downloads. These should be tested/design-reviewed. No source code, actual CI, operational deployment or security/performance proof exists at this baseline.
