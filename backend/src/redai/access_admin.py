"""Administrator-only catalog of groups and project role templates."""
from dataclasses import asdict, dataclass
from typing import Any, Literal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from redai.access_policy import PERMISSIONS
from redai.identity import InvalidIdentity, new_id
from redai.user_admin import AdminConflict, UserMissing, require_admin

Kind = Literal["group", "role"]


@dataclass(frozen=True)
class Definition:
    id: UUID
    kind: Kind
    name: str
    revision: int
    member_ids: list[UUID]
    permissions: list[str]


@dataclass(frozen=True)
class DefinitionPage:
    items: list[Definition]
    next_offset: int | None


@dataclass(frozen=True)
class DefinitionChanges:
    name: str
    member_ids: list[UUID]
    permissions: list[str]


def migrate_access(database_url: str) -> None:
    with psycopg.connect(database_url, connect_timeout=5) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(728341904)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS redai_access_schema_revision (
                revision integer PRIMARY KEY
            )
        """)
        rows = conn.execute(
            "SELECT revision FROM redai_access_schema_revision ORDER BY revision"
        ).fetchall()
        if rows == [(1,)]:
            return
        if rows:
            raise RuntimeError("Unknown access schema revision")
        conn.execute("""
            CREATE TABLE access_definition (
                id uuid PRIMARY KEY,
                kind text NOT NULL CHECK (kind IN ('group', 'role')),
                name text NOT NULL CHECK (length(name) BETWEEN 1 AND 100),
                revision integer NOT NULL DEFAULT 1 CHECK (revision > 0),
                permissions text[] NOT NULL DEFAULT '{}',
                CHECK (kind = 'role' OR cardinality(permissions) = 0),
                UNIQUE(id, kind)
            )
        """)
        conn.execute("""
            CREATE UNIQUE INDEX access_definition_name_idx
            ON access_definition(kind, lower(name))
        """)
        conn.execute("""
            CREATE TABLE access_group_member (
                group_id uuid NOT NULL,
                kind text NOT NULL DEFAULT 'group' CHECK (kind = 'group'),
                user_id uuid NOT NULL REFERENCES identity_user(id),
                PRIMARY KEY(group_id, user_id),
                FOREIGN KEY(group_id, kind) REFERENCES access_definition(id, kind)
            )
        """)
        conn.execute("CREATE INDEX access_group_member_user_idx ON access_group_member(user_id)")
        conn.execute("""
            CREATE TABLE access_audit_event (
                id uuid PRIMARY KEY,
                actor_id uuid NOT NULL REFERENCES identity_user(id),
                target_id uuid NOT NULL REFERENCES access_definition(id),
                before_data jsonb,
                after_data jsonb NOT NULL,
                channel text NOT NULL DEFAULT 'rest' CHECK (channel = 'rest'),
                occurred_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        conn.execute("INSERT INTO redai_access_schema_revision VALUES (1)")


def _definition(row: dict[str, Any]) -> Definition:
    return Definition(
        row["id"], row["kind"], row["name"], row["revision"],
        row["member_ids"], row["permissions"],
    )


def _snapshot(item: Definition) -> dict[str, Any]:
    result = asdict(item)
    result["id"] = str(item.id)
    result["member_ids"] = [str(member) for member in item.member_ids]
    return result


_SELECT = """
    SELECT d.id, d.kind, d.name, d.revision, d.permissions,
        ARRAY(SELECT m.user_id FROM access_group_member m
            WHERE m.group_id = d.id ORDER BY m.user_id) AS member_ids
    FROM access_definition d
"""


class AccessAdminService:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def list_definitions(
        self, token: str, kind: Kind, offset: int = 0, limit: int = 25,
    ) -> DefinitionPage:
        with psycopg.connect(
            self.database_url, connect_timeout=5, row_factory=dict_row
        ) as conn:
            require_admin(conn, token)
            if kind not in ("group", "role") or not 0 <= offset <= 10000 or not 1 <= limit <= 50:
                raise InvalidIdentity("Invalid page")
            rows = conn.execute(
                _SELECT + " WHERE d.kind = %s ORDER BY lower(d.name), d.id LIMIT %s OFFSET %s",
                (kind, limit + 1, offset),
            ).fetchall()
            return DefinitionPage(
                [_definition(row) for row in rows[:limit]],
                offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
            )

    def save(
        self, token: str, kind: Kind, changes: DefinitionChanges,
        target: UUID | None = None, revision: int | None = None,
    ) -> Definition:
        with psycopg.connect(
            self.database_url, connect_timeout=5, row_factory=dict_row
        ) as conn:
            # Same serialization as user administration.
            conn.execute("SELECT pg_advisory_xact_lock(728341903)")
            actor = require_admin(conn, token)
            name = changes.name.strip()
            members = sorted(set(changes.member_ids))
            permissions = sorted(set(changes.permissions))
            if (
                kind not in ("group", "role") or not 1 <= len(name) <= 100
                or len(members) > 250 or not set(permissions) <= PERMISSIONS
                or (kind == "group" and permissions) or (kind == "role" and members)
            ):
                raise InvalidIdentity("Invalid access definition")
            before = None
            if target is not None:
                row = conn.execute(
                    _SELECT + " WHERE d.id = %s AND d.kind = %s FOR UPDATE OF d",
                    (target, kind),
                ).fetchone()
                if row is None:
                    raise UserMissing
                before = _definition(row)
                if before.revision != revision:
                    raise AdminConflict("stale_revision")
            if members:
                found = conn.execute(
                    "SELECT id FROM identity_user WHERE id = ANY(%s)", (members,),
                ).fetchall()
                if len(found) != len(members):
                    raise InvalidIdentity("Unknown group member")
            result = Definition(
                target or new_id(), kind, name,
                before.revision + 1 if before else 1, members, permissions,
            )
            if before is None:
                conn.execute("""
                    INSERT INTO access_definition(id, kind, name, permissions)
                    VALUES (%s, %s, %s, %s)
                """, (result.id, kind, name, permissions))
            else:
                conn.execute("""
                    UPDATE access_definition SET name = %s, permissions = %s, revision = %s
                    WHERE id = %s
                """, (name, permissions, result.revision, result.id))
                conn.execute("DELETE FROM access_group_member WHERE group_id = %s", (result.id,))
            if members:
                with conn.cursor() as cursor:
                    cursor.executemany(
                        "INSERT INTO access_group_member(group_id, user_id) VALUES (%s, %s)",
                        [(result.id, member) for member in members],
                    )
            conn.execute("""
                INSERT INTO access_audit_event(id, actor_id, target_id, before_data, after_data)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                new_id(), actor, result.id,
                Jsonb(_snapshot(before)) if before else None, Jsonb(_snapshot(result)),
            ))
            return result
