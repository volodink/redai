# ADR-0007: First local identity slice

Status: proposed for maintainer review. Refs #9, TASK-005, REQ-005,006,010,026,045,046.

Use the existing locked psycopg dependency for an additive, transactional SQL migration with an explicit schema revision and advisory lock. This is a deliberately small intermediate approach instead of adding SQLAlchemy/Alembic and regenerating dependencies in this slice. Review migration-tool adoption before expanding the schema; preserve migration 1 on existing installations. No destructive downgrade. IDs are UUIDv7.

Passwords use standard-library scrypt N=2^15, r=8, p=3, random salt, versioned encoding and constant-time comparison. Local provisioning is a trusted CLI only; no public registration or default credentials. The first admin flag is stored, not yet a project permission grant. Opaque 256-bit random session tokens are hashed in PostgreSQL; eight-hour absolute expiry, Secure HttpOnly SameSite=Strict host-only cookie, logout revocation and active-user check on every lookup. REST adapter requires configured exact Origin for login/logout and redacts validation errors. The Caddy demo retains outer Basic Auth and exposes only the three local identity routes plus liveness. MCP remains metadata-only and disabled publicly.

Shared database fixed-window global/account budgets and per-process nonblocking KDF concurrency cap bound admitted login work. A global budget may cause denial of service for legitimate users; demo protection remains mandatory. Add distributed client-aware controls, monitoring, retention, recovery, password changes, MFA and LDAP before public production auth. No production security certification.

Authentication audit records provision, login success/failure, logout with actor where known; no passwords, tokens or failed email values. Full audit retention, correlation and DB role separation remain pending. User data is not exposed through MCP; scoped credentials, groups, RBAC and LDAP/AD remain subsequent slices.
