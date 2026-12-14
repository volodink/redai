# Local identity — Phase 1, slice 1

Refs #9, REQ-005,026,045,046 (partial). Review ADR-0007. No claim of complete Phase 1 or MVP.

## Operator steps

The API applies additive schema revision 1 at startup when REDAI_IDENTITY_ORIGIN is set. Local Compose defaults to http://localhost:5173; demo sets its exact HTTPS IP origin. The secure session cookie is never downgraded. Use localhost for dev or a trusted HTTPS endpoint. To provision a local admin after the reviewed version is deployed, use the appropriate Compose project and file:

```bash
# Demo; run as trusted root, from the current release directory:
cd /opt/redai/current
docker compose --env-file /etc/redai/demo.env -f compose.demo.yaml exec api \
  python -m redai.identity_cli create-admin --email admin@example.com --name Administrator
```

Enter a unique password (15–256 characters) twice at the hidden prompts. Replace the example email. No default administrator, public registration or secrets in command arguments. Duplicate addresses fail. Do not send passwords in chat. For local dev, use docker compose exec api with the same Python command.

## REST contract

POST /api/v1/auth/login: JSON email and password; requires the exact configured Origin. Successful response contains only id, email, display_name, is_admin; sets __Host-redai-session cookie (Secure, HttpOnly, SameSite=Strict, Path=/, eight-hour expiry). Invalid credentials: 401 generic; budget exceeded: 429; invalid origin: 403; disabled/unavailable: 503. Validation errors never reflect the input. GET /api/v1/auth/me: active authenticated principal or 401. POST /api/v1/auth/logout: exact Origin required, revokes presented session, expires cookie, 204. No token in JSON or browser storage. Caddy keeps outer Basic Auth, strips its Authorization header and limits auth request bodies to 16KB. Unrelated APIs and MCP remain blocked. Session cookies are distinct from the metadata-only dev bearer gate.

The demo interface shows local login and current principal, and allows logout. UI labels EN/RU/LV. Phase 1.2a adds [administrator-only user management](USER_ADMIN.md) and global administration authorization. No self-service password recovery, LDAP, groups, project RBAC, MFA, PAT or OAuth2 yet. No project data operations exist. Rate budgets: five per canonical email per fixed five-minute window, 30 global per minute, two concurrent KDF operations per API process; all attempts count. Fixed-window boundary bursts and denial-of-service potential mean this is not a production auth service. Full audit correlation, retention, session pruning, distributed abuse controls, DB role separation and recovery are follow-up work.

## Tests

Integration tests require a disposable PostgreSQL instance specified with REDAI_TEST_DATABASE_URL. Tests create and remove an isolated schema and do not touch an existing application schema. CI provisions a fresh service. Unit and browser tests do not require actual production credentials. Browser tests mock REST responses; real browser-to-demo integration requires post-deploy verification.
