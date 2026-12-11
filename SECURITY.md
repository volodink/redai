# Security and privacy

Status: requirements and design targets, not certification or audit results. Target OWASP ASVS L2 and GDPR-oriented controls; applicable legal obligations depend on deployment.

## Threat boundaries
Browser/REST/MCP, worker and queue, database, S3, LDAP, webhooks/SCM, model gateway and backups. Threats: credential theft, broken object/field authorization, cross-project search leakage, malicious uploads, stored XSS/Markdown, SSRF, webhook spoofing/replays, prompt injection, confused deputy, resource exhaustion, secret exposure and destructive actions.

## Required controls
- TLS, safe sessions/cookies and CSRF controls where applicable; local authentication, LDAP/AD, TOTP, brute-force throttling, password security and emergency local admin (proposed).
- Default deny and least privilege; enforce project, issue, field, role, workflow and credential scopes on all channels; authorization before counts, snippets, exports and downloads.
- PAT expiry/revocation, service identities, OAuth2, encrypted secrets, safe rotation and logs that never contain credentials.
- Validate uploaded size/type, scan malicious content, isolate objects and restrict downloads. Sanitize Markdown/Mermaid; block untrusted HTML/script. Restrict outgoing destinations and model endpoints to prevent SSRF.
- Audit authentication, permissions, settings and mutations including old/new values where safe, actor, channel, credential/tool identifiers and correlation ID. Append-only at application layer, access/retention restrictions.
- MCP client restrictions, approval for sensitive actions, dry-run, rate limits and kill switch; AI data policy enforced before retrieval and before sending to models. Proposed classification: Public, Internal, Confidential, Restricted. No telemetry by default.
- Data export/deletion/retention, soft delete/archive/restore/purge; ensure S3/index/backup retention behavior is explicit.
- Coordinated backups with PostgreSQL PITR and object versioning; verify RPO <=15 min and RTO <=4h through drills. Encryption and restricted backup access.

## Tests and disclosure
Negative tests for project, issue and field visibility, expired/revoked credentials, workflow, approval replay, webhook signatures, search leakage and upload abuse. Threat model and dependency/SBOM/security scan in release evidence. No secrets or real customer data in fixtures. Report vulnerabilities privately via the repository's private vulnerability reporting if enabled; do not post exploit details publicly. A maintainer contact/reporting channel must be established before public release.
