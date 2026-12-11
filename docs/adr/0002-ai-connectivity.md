# ADR-0002: External AI connectivity first

Status: accepted direction. Requirements: REQ-006,015–017,031,032.

Decision: REST and external MCP from day zero, optional existing LiteLLM-compatible gateway, no custom provider router or built-in agent in MVP. Same permissions and business logic across interfaces. Scoped identity, client policy, human approval, kill switch and audit.
Consequences: core app works without model providers; search can extend to semantic/hybrid. Official Python SDK and Streamable HTTP are implementation proposals to validate, not pinned protocol versions.
