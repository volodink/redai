# User administration — Phase 1.2a

Refs #9, partial REQ-005,010,026,045. Administrator-only page in the sidebar, EN/RU/LV, paginated list, create/edit, activate/block, global admin assignment, optional password reset and random password generator. No default password. Password length 15–256. The CLI now reports safe validation messages. No user deletion or self-edit; use another authorized administrator for changes to your account.

## REST
GET /api/v1/admin/users?offset=0&limit=50 returns items and next_offset (nullable). POST same path creates an account (201). PUT /api/v1/admin/users/{id} updates full metadata with required revision and optional new password. JSON keys: email, display_name, is_admin, is_active; password required for create. Responses contain only id, email, display_name, is_admin, is_active, revision. Every call requires active session and live admin privilege; POST/PUT require exact Origin. 401 unauthenticated, 403 forbidden, 404 unknown target, 409 duplicate/self-edit/stale, 422 invalid input, 429 KDF busy, 503 unavailable. No password/hash/token in audit or response. No MCP access. Changes to email/password/role/active state revoke target sessions immediately. Self-edit denied to preserve active administrator.

## Deployment and recovery
Startup applies an independent additive admin schema revision after identity revision 1. Existing accounts and sessions remain. Previous local-identity image can read existing accounts after migration, but cannot administer them; rollback is application-only, not data rollback. Review and back up the demo database before merge. Caddy Basic Auth remains and only the user-admin API prefix is newly exposed behind it. This is demo-grade, not production security certification. Groups, configurable project roles, project permissions, own-profile editing and password change, forced first-login password rotation, LDAP/MFA/PAT/OAuth2 remain pending. Initial credentials must be communicated privately by the operator.

## Verification
CI integration tests use isolated PostgreSQL schemas; exercise permissions, duplicate emails, stale revision, session invalidation, self-management denial, migration compatibility and audit redaction. Playwright tests mock API; real demo verification requires admin login, user creation, second-user login and denial of admin routes.
