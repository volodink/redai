# Conceptual data model

Draft logical model, not an implemented schema. SQL types, constraints and migrations need design review.

| Domain | Entities and relationships |
|---|---|
| Identity | User, Group, GroupMember, Role, Permission, RolePermission, ProjectMembership, Credential, OAuthClient, ServiceAccount |
| Projects | Project(parent_id), ProjectTracker, Category, Version, shared version visibility |
| Workflow | Tracker, Status(open/closed), Transition(role,tracker,from,to), FieldRule |
| Issues | Issue(project,tracker,status,author,assignee,priority,parent,category,version,start,due,estimate,progress,privacy), IssueRelation, Watcher, Comment, Journal |
| Fields | FieldDefinition(entity_type,type,configuration), FieldValue, field visibility/edit/validation rules |
| Files | Attachment(owner,object_key,size,checksum,mime,scan_state,lifecycle_state) |
| Time | TimeEntry(issue/project,user,activity,date,duration), Activity |
| Views | SavedView(owner,scope,filter AST,sort,group,columns,renderer config), ViewShare, ViewPin, UserPreference |
| Integrations | RepositoryLink, SCMEvent, IssueSCMLink, WebhookSubscription, Delivery, Notification |
| AI | MCPClient, ClientPolicy, Approval, ModelGatewayConfig, IndexJob, SearchDocument |
| System | AuditEvent, DomainEvent/Outbox, lifecycle metadata, backup/job metadata |

## Invariants
Issue identity: immutable UUID + unique global sequential number + project-scoped key. Proposed UUIDv7 and historical aliases on project moves; never reuse public numbers. Parent projects/issues cannot form cycles. All membership/field visibility checks apply to joins and aggregate data. Trackers and workflow transitions must be valid in project context. Audit actor/channel/correlation, distinguish entity journals from system audit. Never store plaintext PATs; encrypt necessary integration secrets. Soft deletion and archive state apply to direct reads, search and exports. Object deletion and index cleanup must be coordinated with lifecycle state, retry and restore.

Proposed field storage options (typed value tables vs JSONB) require query/index and validation spike. Saved filter AST must be validated, bounded and versioned; do not execute arbitrary SQL or code. DB schema is not finalized.
