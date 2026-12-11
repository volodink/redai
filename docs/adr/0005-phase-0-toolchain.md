# ADR-0005: First foundation engineering slice

Status: proposed, pending review and CI. Requirements: REQ-003,004,019,020,021,028,029,031,032,036,037.

Use Python 3.12, Node 22, React 19, Vite 7 and Tailwind 4; official MCP SDK 1.x bounded below 2. Dev Compose uses PostgreSQL 17, Redis 7, SeaweedFS S3-compatible development service (see ADR-0006, supersedes earlier storage choice) and idle Celery worker/beat. The SDK is mounted into FastAPI with its session manager lifespan. A temporary opt-in local bearer gate protects the metadata-only REST and MCP surface. It is not production identity and grants no project access. Default theme SynthWave, four theme tokens and EN/RU/LV dictionaries; local preference persistence until user accounts exist.

Consequences: validate dependencies, lock versions/digests, test protocol and local container boot, review licenses and replacement of dev gate in identity slice. No production deployment or security certification. See docs/specs/PHASE_0.md.
