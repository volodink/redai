# ADR-0006: SeaweedFS development object storage

Date: 2026-12-11. Status: development default; production validation pending. Requirements: REQ-003,029,034,044,045.

Context: MinIO is no longer desired by the product owner, and its original Quay image failed to pull in CI. RedAI needs a maintained open-source S3-compatible store with a path to versioning and backup. Garage was considered; SeaweedFS is preferred for the documented broader S3 feature set including versioning.

Decision: use the open-source Apache-2.0 SeaweedFS image chrislusf/seaweedfs:4.57, published release 2026-12-07, in single-node mini mode for local Compose. Require explicit credentials and pre-create a bucket. Use a new data volume; do not reinterpret any old MinIO volume. No migration of existing objects is attempted. Expose only S3 on host loopback; isolate internal management endpoints from the default app network. The development credential is not a production IAM policy. Use provider-neutral S3 configuration and SDK contracts for the future attachment module; external S3 remains supported.

CI must verify signed object round-trip and anonymous read denial. Production requirements still include scoped credentials, TLS, versioning, presigned URL and multipart compatibility, security review, data persistence, backup and recovery drills. Image tag pinned, digest/SBOM review pending. This change does not implement attachment storage or production backup.

Sources:
- https://github.com/seaweedfs/seaweedfs/releases/tag/4.57
- https://github.com/seaweedfs/seaweedfs/wiki/Quick-Start-with-weed-mini
- https://github.com/seaweedfs/seaweedfs
- https://hub.docker.com/r/chrislusf/seaweedfs/tags
