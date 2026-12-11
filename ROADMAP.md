# Roadmap

No dates committed. Foundation v0.1.0 is a planning baseline, not a shipped app.

| Stage | Outcome |
|---|---|
| 0 Foundation | Repo, CI, Compose development environment, shared contracts, design tokens, authenticated minimal MCP endpoint and REST |
| 1 Identity | Local/LDAP identity, users/groups/RBAC, scoped PAT/OAuth2/service accounts and audit |
| 2 Projects and workflow | Nested projects, trackers/statuses, memberships and workflow |
| 3 Issue core | Issues, comments/history, relations/subtasks, attachments, minimal time, MCP and table/inspector |
| Dogfood alpha | After tested backup/restore and access gates, move real internal work from GitHub Issues; keep fallback |
| 4 Customization | Fields, field rules, dynamic schemas, filters and saved views |
| 5 Integration | Notification, webhooks, jobs, SCM, AI governance and approval |
| 6 Search | FTS, indexing, gateway, semantic/hybrid and natural language search |
| 7 Productivity | Universal views, Kanban/Gantt/calendar, planning/time reports, dashboards, themes and Control Center completeness |
| 8 MVP hardening | Security/performance/recovery tests, localization, docs, deployment and release |

Ordering is a proposed dependency plan; security, audit, localization, backups and MCP evolve from foundation rather than being deferred to final phases. MCP minimal auth in phase 0 must not expose product data before phase 1 authorization. See [development plan](DEVELOPMENT_PLAN.md).

Post-MVP: native AI agent, wiki, Scrum/sprints, automation engine, installable plugins, advanced widget/page builder, timesheets/billing, SCM code browsing, admin MCP mutations, Kubernetes/HA.
