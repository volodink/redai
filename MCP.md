# MCP and AI connectivity

MCP is a first-class external integration surface from the foundation phase, not a built-in chatbot. Core features must work when the AI gateway is disabled.

## Transport and identity
Proposed official Python MCP SDK, Streamable HTTP endpoint (candidate /mcp). Use OAuth2 or scoped service/PAT credentials where compatible with the supported protocol and clients; validate current MCP authorization requirements during implementation. Never accept arbitrary client-supplied actor identity. Resolve authenticated principal, credential scopes, client policy and project membership for every tool/resource operation. No hidden admin bypass.

## Proposed tool families
- projects: list/get; create/update when authorized.
- issues: list/get/create/update, allowed transitions, comments, relations, subtasks, watchers, attachments, history, metadata.
- time: list/log/update permitted entries and reports.
- fields: schema, definitions visible to caller, validation and values.
- search and views: filter/query, lexical or hybrid where enabled, get/execute saved view.
- workflow: allowed statuses/actions and structured validation errors.

Resources: permission-filtered issue/project/schema representations with stable IDs. Prompts: discoverable templates for triage, issue creation and status summaries; never grant permissions. Tool names, schemas, pagination and attachment transport are proposed, not implemented. Admin mutations and native agent are post-MVP.

## Governance
Default deny; enforce RBAC, scopes, per-client/project/operation policy, rate limits, kill switch, audit and critical-action approval. Dry runs preview effects without mutating domain records. Proposed approval binds principal, operation, target, payload hash, expiry and version; revalidate before execution and prevent replay. Denials must not leak hidden content. Treat retrieved text, tool outputs, attachments and model instructions as untrusted. External providers see only data permitted by classification/project/field policy. No secrets in tool schemas, resources or logs.

## Gateway
Use configurable OpenAI-compatible gateway, optionally LiteLLM, independent chat and embedding configuration. RedAI owns permissions, retrieval and governance; gateway owns provider routing. No mandatory external model. Test client interoperability, schema compatibility, RBAC parity and audit attribution in CI.
