# Architecture decision records

Accepted means the product direction was selected during discovery; proposed implementation details are not automatically accepted.

| ADR | Status | Decision |
|---|---|---|
| [0001](0001-product-and-architecture.md) | Accepted | Standalone self-hosted modular monolith |
| [0002](0002-ai-connectivity.md) | Accepted direction | Shared REST/MCP, optional gateway |
| [0003](0003-design.md) | Accepted direction | Jira-like UI and theme system |
| [0004](0004-delivery.md) | Accepted direction | Fully open AGPL v3, monorepo and vertical slices |
| [0005](0005-phase-0-toolchain.md) | Proposed | First engineering slice and temporary dev gate |
| [0006](0006-seaweedfs-storage.md) | Development default | SeaweedFS replaces MinIO; standard S3 contract retained |

| [0007](0007-local-identity.md) | Proposed | First local identity, migration and session slice |

| [0008](0008-user-admin.md) | Proposed | User administration and global privilege |

| [0009](0009-access-catalog.md) | Proposed | Groups and project role templates |

See [open decisions](../OPEN_DECISIONS.md). New ADRs: context, options, decision, consequences, status, requirement IDs and date.
