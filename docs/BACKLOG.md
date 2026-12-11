# Implementation backlog

Source of truth: [REQUIREMENTS.yaml](../REQUIREMENTS.yaml). Mapping: [requirements-map.json](requirements-map.json). All 50 requirement IDs have at least one linked GitHub work item. Groups are coarse planning issues, not completed implementation or a full task breakdown. Split into smaller PR-sized tasks as necessary.

| Issue | Workstream | Requirement IDs |
|---|---|---|
| [#2](https://github.com/volodink/redai/issues/2) | P0-01: Dependency locks | REQ-003, REQ-036, REQ-037 |
| [#3](https://github.com/volodink/redai/issues/3) | P0-02: Quality and supply chain | REQ-035, REQ-037, REQ-045 |
| [#4](https://github.com/volodink/redai/issues/4) | P0-03: S3 compatibility | REQ-003, REQ-044, REQ-045 |
| [#5](https://github.com/volodink/redai/issues/5) | P0-04: Recovery | REQ-029, REQ-044, REQ-047 |
| [#6](https://github.com/volodink/redai/issues/6) | P0-05: UI foundation | REQ-020, REQ-021, REQ-028 |
| [#7](https://github.com/volodink/redai/issues/7) | P0-06: GitHub governance | REQ-036, REQ-037, REQ-039, REQ-042 |
| [#8](https://github.com/volodink/redai/issues/8) | P0-07: Traceability | REQ-038, REQ-039, REQ-040, REQ-042 |
| [#9](https://github.com/volodink/redai/issues/9) | P1: Identity and access | REQ-005, REQ-006, REQ-010, REQ-026, REQ-032, REQ-045 |
| [#10](https://github.com/volodink/redai/issues/10) | P2: Projects and workflow | REQ-007, REQ-008, REQ-009, REQ-010, REQ-027, REQ-030 |
| [#11](https://github.com/volodink/redai/issues/11) | P3: Issue core | REQ-011, REQ-022, REQ-024, REQ-026, REQ-046, REQ-047 |
| [#12](https://github.com/volodink/redai/issues/12) | Dogfood alpha | REQ-001, REQ-002, REQ-004, REQ-031, REQ-040, REQ-044, REQ-045 |
| [#13](https://github.com/volodink/redai/issues/13) | P4: Custom fields | REQ-012, REQ-013, REQ-014, REQ-027, REQ-050 |
| [#14](https://github.com/volodink/redai/issues/14) | P5: Notifications and integrations | REQ-018, REQ-019, REQ-026, REQ-031, REQ-032, REQ-033, REQ-041 |
| [#15](https://github.com/volodink/redai/issues/15) | P6: Search and gateway | REQ-015, REQ-016, REQ-031, REQ-045 |
| [#16](https://github.com/volodink/redai/issues/16) | P7: Planning and workspace | REQ-020, REQ-021, REQ-024, REQ-025, REQ-028, REQ-048, REQ-049, REQ-050 |
| [#17](https://github.com/volodink/redai/issues/17) | P8: MVP release validation | REQ-002, REQ-029, REQ-034, REQ-035, REQ-037, REQ-038, REQ-042, REQ-043, REQ-044, REQ-045, REQ-047, REQ-048 |
| [#18](https://github.com/volodink/redai/issues/18) | Post-MVP: Native agent and wiki | REQ-017, REQ-023 |

## Dependencies and review
Phase 0 closure before Phase 1. Identity and access before exposing product data. Projects/workflow before issue core; dogfood after core and verified recovery. Custom fields, integration, search and productivity slices follow the roadmap. Post-MVP items remain out of scope. PRs reference issues and requirement IDs. Do not equate an issue/PR closure with full requirement acceptance. Update the map when adding or splitting issues, and keep acceptance evidence in specifications and CI.

The offline traceability check confirms the mapping covers all declared IDs, uses unique issue references and preserves MVP/Post-MVP boundaries. It does not query live issue status or validate functionality.
