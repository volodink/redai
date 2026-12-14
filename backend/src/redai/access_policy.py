"""Project-role vocabulary and deny-by-default evaluator for future project use cases."""
from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

PERMISSIONS = frozenset({
    "project.view", "project.edit", "project.members.manage",
    "issue.view", "issue.create", "issue.edit", "issue.comment",
    "issue.transition", "issue.attach", "time.log", "time.view",
})


@dataclass(frozen=True)
class ProjectGrant:
    project_id: UUID
    subject_id: UUID
    subject_is_group: bool
    permissions: frozenset[str]


def project_allows(
    *, active: bool, global_admin: bool, user_id: UUID, group_ids: frozenset[UUID],
    project_id: UUID, permission: str, grants: Iterable[ProjectGrant],
) -> bool:
    """Inputs must be resolved from trusted database records in the caller's transaction.

    No global role assignment, implicit public access, ancestor inheritance or credential
    scope bypass is implied. Future project services must check those boundaries separately.
    """
    if not active or permission not in PERMISSIONS:
        return False
    if global_admin:
        return True
    return any(
        grant.project_id == project_id and permission in grant.permissions
        and (
            grant.subject_id in group_ids if grant.subject_is_group
            else grant.subject_id == user_id
        )
        for grant in grants
    )
