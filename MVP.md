# MVP scope

Normative baseline: [REQUIREMENTS.yaml](REQUIREMENTS.yaml). MVP is substantial; deliver incrementally without conflating dogfood alpha with complete MVP.

| Area | Included |
|---|---|
| Identity | Local auth, LDAP/AD, PAT, OAuth2, service accounts, users/groups and project RBAC |
| Core | Nested projects, configurable trackers/statuses/workflow, rich issues, relations, subtasks, comments, watchers, attachments, history, categories, versions and private issues |
| Customization | Universal custom fields and declarative field rules; dynamic schema and permission-aware filters |
| Views | Table, Kanban, Gantt, Calendar, saved personal/project/global views, filters, inline edits and split view |
| Personal | Dashboard with predefined widgets, favorites, my work, deadlines, recent items, calendar and notification center |
| Planning/time | Versions/roadmap, dependencies, dates/progress, estimates, manual time logging and reports |
| AI connectivity | REST and MCP day zero; optional model gateway, lexical/vector/hybrid search, supported attachment indexing, governance and approvals |
| Integrations | SMTP, notifications, outgoing webhooks; GitHub/GitLab/Gitea SCM links and inbound events |
| Admin/operations | Control Center, audit, retention/recycle bin, backups/recovery, health/jobs/indexing, security/privacy and Docker Compose |
| UX/docs | EN/RU/LV, Markdown editor, themes, Jira-like navigation, docs-as-code and agent guidance |

## Excluded
Built-in AI assistant/agent; Wiki/knowledge base; sprint/Scrum planning, story points, velocity and burndown; timer/timesheet approval/billing; full dashboard/widget builder; installable plugin ecosystem; native automation rule engine; SCM code browsing/diff/review; MCP admin mutations; HA/Kubernetes and SaaS multi-tenancy; Redmine import/API compatibility. OIDC login is not selected (OAuth2 for API/MCP is distinct). Mockups containing any excluded functionality do not change this list.

## Release gate
Every MVP requirement must have acceptance evidence or an explicit owner-approved change to scope. A target that fails validation is an open gap, not a feature marked complete.
