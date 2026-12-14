"""User administration use cases. Check current session and privilege in each transaction."""
from dataclasses import asdict, dataclass
from typing import Any
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from redai.identity import (
    InvalidIdentity,
    hash_password_bounded,
    new_id,
    normalize_email,
    token_digest,
)


class AdminDenied(Exception):
    """No current administrator privilege."""


class AdminUnauthenticated(AdminDenied):
    """No active session."""


class UserMissing(Exception):
    """Target not found."""


class AdminConflict(Exception):
    """Stale revision or prohibited self-management."""


@dataclass(frozen=True)
class ManagedUser:
    id: UUID
    email: str
    display_name: str
    is_admin: bool
    is_active: bool
    revision: int


@dataclass(frozen=True)
class UserPage:
    items: list[ManagedUser]
    next_offset: int | None


@dataclass(frozen=True)
class UserChanges:
    email: str
    display_name: str
    is_admin: bool
    is_active: bool


def migrate_admin(database_url: str) -> None:
    """Independent additive module revision; compatible with the original identity reader."""
    with psycopg.connect(database_url, connect_timeout=5) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(728341902)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS redai_admin_schema_revision (
                revision integer PRIMARY KEY
            )
        """)
        rows = conn.execute(
            "SELECT revision FROM redai_admin_schema_revision ORDER BY revision"
        ).fetchall()
        if rows == [(1,)]:
            return
        if rows:
            raise RuntimeError("Unknown administration schema revision")
        conn.execute("""
            ALTER TABLE identity_user ADD COLUMN admin_revision integer
                NOT NULL DEFAULT 1 CHECK (admin_revision > 0)
        """)
        conn.execute("""
            CREATE TABLE identity_admin_audit_event (
                id uuid PRIMARY KEY,
                actor_id uuid NOT NULL REFERENCES identity_user(id),
                target_id uuid NOT NULL REFERENCES identity_user(id),
                event_type text NOT NULL CHECK (event_type IN ('user_created', 'user_updated')),
                before_data jsonb,
                after_data jsonb NOT NULL,
                password_changed boolean NOT NULL,
                occurred_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        conn.execute("INSERT INTO redai_admin_schema_revision(revision) VALUES (1)")


def _user(row: dict[str, Any]) -> ManagedUser:
    return ManagedUser(
        row["id"], row["email"], row["display_name"],
        row["is_admin"], row["is_active"], row["admin_revision"],
    )


def _snapshot(user: ManagedUser) -> dict[str, Any]:
    data = asdict(user)
    data["id"] = str(user.id)
    return data


def require_admin(conn: psycopg.Connection[dict[str, Any]], token: str) -> UUID:
    digest = token_digest(token)
    if digest is None:
        raise AdminUnauthenticated
    row = conn.execute("""
        SELECT u.id, u.is_admin FROM identity_user u
        JOIN identity_session s ON s.user_id = u.id
        WHERE s.token_hash = %s AND s.revoked_at IS NULL
            AND s.expires_at > now() AND u.is_active
        FOR SHARE OF u, s
    """, (digest,)).fetchone()
    if row is None:
        raise AdminUnauthenticated
    if not row["is_admin"]:
        raise AdminDenied
    actor: UUID = row["id"]
    return actor


def _validated(changes: UserChanges) -> UserChanges:
    name = changes.display_name.strip()
    if not 1 <= len(name) <= 100:
        raise InvalidIdentity("Display name must contain 1 to 100 characters")
    return UserChanges(normalize_email(changes.email), name, changes.is_admin, changes.is_active)


def _audit(
    conn: psycopg.Connection[dict[str, Any]], actor: UUID,
    before: ManagedUser | None, after: ManagedUser, password_changed: bool,
) -> None:
    conn.execute("""
        INSERT INTO identity_admin_audit_event(
            id, actor_id, target_id, event_type, before_data, after_data, password_changed
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        new_id(), actor, after.id, "user_created" if before is None else "user_updated",
        Jsonb(_snapshot(before)) if before is not None else None,
        Jsonb(_snapshot(after)), password_changed,
    ))


class UserAdminService:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def list_users(self, token: str, offset: int = 0, limit: int = 50) -> UserPage:
        with psycopg.connect(
            self.database_url, connect_timeout=5, row_factory=dict_row
        ) as conn:
            require_admin(conn, token)
            if not 0 <= offset <= 10000 or not 1 <= limit <= 100:
                raise InvalidIdentity("Invalid page")
            rows = conn.execute("""
                SELECT id, email, display_name, is_admin, is_active, admin_revision
                FROM identity_user ORDER BY email, id LIMIT %s OFFSET %s
            """, (limit + 1, offset)).fetchall()
            return UserPage(
                [_user(row) for row in rows[:limit]],
                offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
            )

    def create_user(self, token: str, changes: UserChanges, password: str) -> ManagedUser:
        with psycopg.connect(
            self.database_url, connect_timeout=5, row_factory=dict_row
        ) as conn:
            # Serialize administrative writes, including competing role changes.
            conn.execute("SELECT pg_advisory_xact_lock(728341903)")
            actor = require_admin(conn, token)
            changes = _validated(changes)
            encoded = hash_password_bounded(password)
            result = ManagedUser(
                new_id(), changes.email, changes.display_name,
                changes.is_admin, changes.is_active, 1,
            )
            conn.execute("""
                INSERT INTO identity_user(
                    id, email, display_name, password_hash, is_admin, is_active
                ) VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                result.id, result.email, result.display_name, encoded,
                result.is_admin, result.is_active,
            ))
            _audit(conn, actor, None, result, True)
            return result

    def update_user(
        self, token: str, target: UUID, revision: int,
        changes: UserChanges, password: str | None,
    ) -> ManagedUser:
        with psycopg.connect(
            self.database_url, connect_timeout=5, row_factory=dict_row
        ) as conn:
            conn.execute("SELECT pg_advisory_xact_lock(728341903)")
            actor = require_admin(conn, token)
            # This slice prohibits editing one's own account via admin routes.
            # Thus an authenticated active administrator always remains.
            if actor == target:
                raise AdminConflict("self_management_denied")
            row = conn.execute("""
                SELECT id, email, display_name, is_admin, is_active, admin_revision
                FROM identity_user WHERE id = %s FOR UPDATE
            """, (target,)).fetchone()
            if row is None:
                raise UserMissing
            before = _user(row)
            if before.revision != revision:
                raise AdminConflict("stale_revision")
            changes = _validated(changes)
            encoded = hash_password_bounded(password) if password is not None else None
            result = ManagedUser(
                target, changes.email, changes.display_name,
                changes.is_admin, changes.is_active, before.revision + 1,
            )
            conn.execute("""
                UPDATE identity_user
                SET email = %s, display_name = %s, is_admin = %s, is_active = %s,
                    password_hash = COALESCE(%s, password_hash), admin_revision = %s
                WHERE id = %s
            """, (
                result.email, result.display_name, result.is_admin, result.is_active,
                encoded, result.revision, target,
            ))
            if (
                password is not None or before.is_active != result.is_active
                or before.is_admin != result.is_admin or before.email != result.email
            ):
                conn.execute("""
                    UPDATE identity_session SET revoked_at = now()
                    WHERE user_id = %s AND revoked_at IS NULL
                """, (target,))
            _audit(conn, actor, before, result, password is not None)
            return result
