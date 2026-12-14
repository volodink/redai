import os
import secrets
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from redai.access_admin import migrate_access
from redai.access_policy import ProjectGrant, project_allows
from redai.identity import (
    IdentityService,
    InvalidIdentity,
    hash_password,
    migrate,
    new_id,
    normalize_email,
    password_matches,
    token_digest,
)
from redai.identity_http import COOKIE
from redai.main import create_app
from redai.settings import Settings
from redai.user_admin import UserAdminService, migrate_admin

ORIGIN = "https://demo.example.test"
PASSWORD = "synthetic-password-for-ci"
EMAIL = "fixture@example.test"
HEADERS = {"Origin": ORIGIN}


@pytest.fixture
def database() -> Iterator[str]:
    dsn = os.getenv("REDAI_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Disposable PostgreSQL integration database not configured")
    schema = "identity_test_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            isolated = make_conninfo(dsn, options=f"-csearch_path={schema}")
            migrate(isolated)
            yield isolated
        finally:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_password_and_identifiers() -> None:
    encoded = hash_password(PASSWORD)
    assert PASSWORD not in encoded
    assert encoded != hash_password(PASSWORD)
    assert password_matches(PASSWORD, encoded)
    assert not password_matches("wrong", encoded)
    assert not password_matches("", encoded)
    assert not password_matches(PASSWORD, "bad")
    assert not password_matches(PASSWORD, "other:00:00")
    with pytest.raises(InvalidIdentity):
        hash_password("short")
    assert new_id().version == 7
    assert new_id() != new_id()
    assert normalize_email(" Fixture@Example.Test ") == EMAIL
    for value in ("not-email", "foo @example.test", "foo@localhost", "ü@example.test"):
        with pytest.raises(InvalidIdentity):
            normalize_email(value)
    assert token_digest("malformed") is None
    token = secrets.token_urlsafe(32)
    digest = token_digest(token)
    assert digest is not None and len(digest) == 32


def test_disabled_identity_and_validation_redaction() -> None:
    with TestClient(create_app(Settings()), base_url=ORIGIN) as client:
        assert client.get("/api/v1/auth/me").status_code == 503
        assert client.post("/api/v1/auth/login", json={
            "email": EMAIL, "password": PASSWORD,
        }, headers=HEADERS).status_code == 503
        invalid = client.post("/api/v1/auth/login", json={
            "email": EMAIL, "password": {"secret": PASSWORD},
        })
        assert invalid.status_code == 422
        assert PASSWORD not in invalid.text
        assert client.post("/api/v1/auth/logout", headers=HEADERS).status_code == 503
    with pytest.raises(RuntimeError, match="requires a database"):
        with TestClient(create_app(Settings(identity_origin=ORIGIN))):
            pass


def test_migration_provision_login_logout_and_audit(database: str) -> None:
    migrate(database)
    service = IdentityService(database)
    user = service.create_admin(EMAIL.upper(), " Fixture Admin ", PASSWORD)
    assert user.email == EMAIL and user.is_admin and user.display_name == "Fixture Admin"
    with pytest.raises(InvalidIdentity):
        service.create_admin("another@example.test", " ", PASSWORD)
    with pytest.raises(psycopg.errors.UniqueViolation):
        service.create_admin(EMAIL, "Duplicate", PASSWORD)
    config = Settings(database_url=database, identity_origin=ORIGIN)
    payload = {"email": EMAIL, "password": PASSWORD}
    with TestClient(create_app(config), base_url=ORIGIN) as client:
        assert client.get("/api/v1/auth/me").status_code == 401
        assert client.post("/api/v1/auth/login", json=payload).status_code == 403
        assert client.post("/api/v1/auth/login", json=payload, headers={
            "Origin": "https://evil.example.test",
        }).status_code == 403
        wrong = client.post("/api/v1/auth/login", json={
            **payload, "password": "incorrect",
        }, headers=HEADERS)
        unknown = client.post("/api/v1/auth/login", json={
            **payload, "email": "unknown@example.test",
        }, headers=HEADERS)
        assert wrong.status_code == unknown.status_code == 401
        assert wrong.json() == unknown.json()
        logged = client.post("/api/v1/auth/login", json=payload, headers=HEADERS)
        assert logged.status_code == 200
        assert logged.json() == {
            "id": str(user.id), "email": EMAIL, "display_name": "Fixture Admin",
            "is_admin": True,
        }
        cookie = logged.headers["set-cookie"]
        for flag in ("Secure", "HttpOnly", "SameSite=strict", "Path=/"):
            assert flag.lower() in cookie.lower()
        assert "Domain=" not in cookie
        token = client.cookies.get(COOKIE)
        assert token is not None and token not in logged.text and PASSWORD not in logged.text
        assert client.get("/api/v1/auth/me").json() == logged.json()
        assert client.post("/api/v1/auth/logout").status_code == 403
        assert client.get("/api/v1/auth/me").status_code == 200
        assert client.post("/api/v1/auth/logout", headers=HEADERS).status_code == 204
        assert client.get("/api/v1/auth/me").status_code == 401
        assert service.principal(token) is None
        assert client.post("/api/v1/auth/logout", headers=HEADERS).status_code == 204
        assert client.post("/mcp", json={}).status_code == 401
    with psycopg.connect(database) as conn:
        stored = conn.execute("SELECT token_hash FROM identity_session").fetchone()
        assert stored is not None and stored[0] == token_digest(token)
        assert token.encode() != stored[0]
        events = conn.execute(
            "SELECT event_type FROM identity_audit_event ORDER BY occurred_at"
        ).fetchall()
        assert [row[0] for row in events] == [
            "local_admin_created", "login_failed", "login_failed", "login_succeeded", "logout",
        ]


def test_expiry_inactive_and_budgets(database: str) -> None:
    service = IdentityService(database)
    user = service.create_admin(EMAIL, "Fixture", PASSWORD)
    session = service.login(EMAIL, PASSWORD)
    assert session is not None and service.principal(session.token) == user
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE identity_session SET expires_at = now() - interval '1 second'")
    assert service.principal(session.token) is None
    session = service.login(EMAIL, PASSWORD)
    assert session is not None
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE identity_user SET is_active = false")
    assert service.principal(session.token) is None
    assert service.login(EMAIL, PASSWORD) is None
    with TestClient(create_app(Settings(database_url=database, identity_origin=ORIGIN)),
                    base_url=ORIGIN) as client:
        # Seed the current window rather than rely on wall-clock boundary timing.
        with psycopg.connect(database) as conn:
            conn.execute("DELETE FROM identity_login_budget")
            conn.execute("""
                INSERT INTO identity_login_budget(bucket, window_start, attempts)
                VALUES ('global', date_trunc('minute', now()), 30)
            """)
        result = client.post("/api/v1/auth/login", json={
            "email": EMAIL, "password": PASSWORD,
        }, headers=HEADERS)
        assert result.status_code == 429
        assert "retry-after" in result.headers
    service.logout("invalid")
    assert service.principal("invalid") is None


def test_unknown_revision(database: str) -> None:
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO redai_schema_revision(revision) VALUES (99)")
    with pytest.raises(RuntimeError, match="Unknown schema revision"):
        migrate(database)


def test_administration_permissions_and_lifecycle(database: str) -> None:
    service = IdentityService(database)
    actor = service.create_admin(EMAIL, "Fixture Admin", PASSWORD)
    migrate_admin(database)
    migrate_admin(database)
    # Base revision remains readable by the previous local identity release.
    migrate(database)
    config = Settings(database_url=database, identity_origin=ORIGIN)
    path = "/api/v1/admin/users"
    payload = {
        "email": "member@example.test", "display_name": "Member",
        "is_admin": False, "is_active": True, "password": PASSWORD,
    }
    with (
        TestClient(create_app(config), base_url=ORIGIN) as admin,
        TestClient(create_app(config), base_url=ORIGIN) as member,
    ):
        assert admin.get(path).status_code == 401
        assert admin.post(path, headers=HEADERS, json=payload).status_code == 401
        assert admin.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": EMAIL, "password": PASSWORD,
        }).status_code == 200
        assert admin.post(path, json=payload).status_code == 403
        assert admin.post(path, headers=HEADERS, json={
            **payload, "password": "short",
        }).status_code == 422
        assert admin.post(path, headers=HEADERS, json={
            **payload, "email": "invalid",
        }).status_code == 422
        created = admin.post(path, headers=HEADERS, json=payload)
        assert created.status_code == 201
        user = created.json()
        assert user["revision"] == 1 and not user["is_admin"]
        assert PASSWORD not in created.text and "password_hash" not in created.text
        target = path + "/" + user["id"]
        assert admin.post(path, headers=HEADERS, json=payload).status_code == 409
        listing = admin.get(path, params={"limit": 1})
        assert listing.status_code == 200 and listing.json()["next_offset"] == 1
        assert len(admin.get(path).json()["items"]) == 2
        assert admin.get(path, params={"limit": 101}).status_code == 422
        assert member.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": payload["email"], "password": PASSWORD,
        }).status_code == 200
        member_token = member.cookies.get(COOKIE)
        assert member_token is not None
        assert member.get(path).status_code == 403
        assert member.post(path, headers=HEADERS, json={
            **payload, "is_admin": True,
        }).status_code == 403
        changes = {key: value for key, value in payload.items() if key != "password"}
        changes["revision"] = 1
        assert member.put(target, headers=HEADERS, json={
            **changes, "is_admin": True,
        }).status_code == 403
        assert admin.put(path + "/" + str(actor.id), headers=HEADERS, json={
            **changes, "is_active": False,
        }).status_code == 409
        assert admin.put(path + "/" + str(uuid4()), headers=HEADERS, json=changes
                         ).status_code == 404
        assert admin.put(target, headers=HEADERS, json={
            **changes, "email": EMAIL,
        }).status_code == 409
        edit = admin.put(target, headers=HEADERS, json={
            **changes, "display_name": "Renamed",
        })
        assert edit.status_code == 200 and edit.json()["revision"] == 2
        assert member.get("/api/v1/auth/me").json()["display_name"] == "Renamed"
        assert admin.put(target, headers=HEADERS, json=changes).status_code == 409
        blocked = admin.put(target, headers=HEADERS, json={
            **changes, "revision": 2, "is_active": False,
        })
        assert blocked.status_code == 200 and not blocked.json()["is_active"]
        assert member.get("/api/v1/auth/me").status_code == 401
        assert service.principal(member_token) is None
        assert member.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": payload["email"], "password": PASSWORD,
        }).status_code == 401
        reset_password = "new-synthetic-password"
        enabled = admin.put(target, headers=HEADERS, json={
            **changes, "revision": 3, "password": reset_password,
        })
        assert enabled.status_code == 200 and enabled.json()["is_active"]
        assert member.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": payload["email"], "password": reset_password,
        }).status_code == 200
        elevated = admin.put(target, headers=HEADERS, json={
            **changes, "revision": 4, "is_admin": True,
        })
        assert elevated.status_code == 200
        assert member.get(path).status_code == 401
        assert member.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": payload["email"], "password": reset_password,
        }).status_code == 200
        assert member.get(path).status_code == 200
        assert admin.put(target, headers=HEADERS, json={
            **changes, "revision": 5, "is_admin": False,
        }).status_code == 200
        assert member.get(path).status_code == 401
        assert admin.post("/api/v1/auth/logout", headers=HEADERS).status_code == 204
        assert admin.get(path).status_code == 401
    with psycopg.connect(database) as conn:
        events = conn.execute("""
            SELECT actor_id, event_type, before_data, after_data, password_changed
            FROM identity_admin_audit_event ORDER BY occurred_at
        """).fetchall()
        assert len(events) == 6 and all(event[0] == actor.id for event in events)
        assert events[0][1] == "user_created" and events[0][2] is None
        assert events[1][2]["display_name"] == "Member"
        assert events[1][3]["display_name"] == "Renamed"
        assert events[3][4] is True and events[4][4] is False
        for event in events:
            assert PASSWORD not in str(event) and reset_password not in str(event)
            assert "password_hash" not in str(event)
    with pytest.raises(InvalidIdentity):
        session = service.login(EMAIL, PASSWORD)
        assert session is not None
        UserAdminService(database).list_users(session.token, limit=101)


def test_admin_unknown_revision(database: str) -> None:
    migrate_admin(database)
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO redai_admin_schema_revision(revision) VALUES (99)")
    with pytest.raises(RuntimeError, match="Unknown administration schema revision"):
        migrate_admin(database)


def test_project_policy_denies_unknown_inactive_and_cross_project() -> None:
    user, group, project, other, stranger = (uuid4() for _ in range(5))
    grants = [
        ProjectGrant(project, user, False, frozenset({"project.view"})),
        ProjectGrant(project, group, True, frozenset({"issue.create"})),
        ProjectGrant(other, user, False, frozenset({"project.edit"})),
        ProjectGrant(project, stranger, False, frozenset({"issue.edit"})),
    ]

    def allowed(permission: str, active: bool = True, admin: bool = False) -> bool:
        return project_allows(
            active=active, global_admin=admin, user_id=user, group_ids=frozenset({group}),
            project_id=project, permission=permission, grants=grants,
        )

    assert allowed("project.view") and allowed("issue.create")
    assert not allowed("project.edit") and not allowed("issue.edit")
    assert not allowed("unknown", admin=True)
    assert not allowed("project.view", active=False, admin=True)
    assert allowed("project.edit", admin=True)
    assert not project_allows(
        active=True, global_admin=False, user_id=user, group_ids=frozenset(),
        project_id=project, permission="issue.create", grants=grants,
    )


def test_access_catalog_permissions_and_audit(database: str) -> None:
    actor = IdentityService(database).create_admin(EMAIL, "Fixture", PASSWORD)
    migrate_access(database)
    migrate_access(database)
    migrate(database)
    config = Settings(database_url=database, identity_origin=ORIGIN)
    path = "/api/v1/admin/access"
    with (
        TestClient(create_app(config), base_url=ORIGIN) as admin,
        TestClient(create_app(config), base_url=ORIGIN) as member,
    ):
        assert admin.get(path + "/group").status_code == 401
        assert admin.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": EMAIL, "password": PASSWORD,
        }).status_code == 200
        created = admin.post("/api/v1/admin/users", headers=HEADERS, json={
            "email": "groupmember@example.test", "display_name": "Member",
            "password": PASSWORD,
        })
        assert created.status_code == 201
        member_id = created.json()["id"]
        assert member.post("/api/v1/auth/login", headers=HEADERS, json={
            "email": "groupmember@example.test", "password": PASSWORD,
        }).status_code == 200
        payload = {"name": "Engineering", "member_ids": [member_id]}
        assert member.get(path + "/group").status_code == 403
        assert member.post(path + "/group", headers=HEADERS, json=payload).status_code == 403
        assert admin.post(path + "/group", json=payload).status_code == 403
        group = admin.post(path + "/group", headers=HEADERS, json=payload)
        assert group.status_code == 201
        assert group.json()["member_ids"] == [member_id]
        assert admin.get(path + "/group").json()["items"] == [group.json()]
        target = path + "/group/" + group.json()["id"]
        assert member.put(target, headers=HEADERS, json={
            **payload, "revision": 1,
        }).status_code == 403
        assert admin.post(path + "/group", headers=HEADERS, json={
            **payload, "name": "engineering",
        }).status_code == 409
        assert admin.post(path + "/group", headers=HEADERS, json={
            "name": "Missing", "member_ids": [str(uuid4())],
        }).status_code == 422
        role = admin.post(path + "/role", headers=HEADERS, json={
            "name": "Developer", "permissions": ["project.view", "issue.create"],
        })
        assert role.status_code == 201
        assert admin.post(path + "/role", headers=HEADERS, json={
            "name": "Invalid", "permissions": ["admin.all"],
        }).status_code == 422
        assert admin.post(path + "/role", headers=HEADERS, json={
            "name": "Wrong kind", "member_ids": [member_id],
        }).status_code == 422
        assert admin.post(path + "/group", headers=HEADERS, json={
            "name": "Wrong kind", "permissions": ["project.view"],
        }).status_code == 422
        assert admin.put(path + "/role/" + group.json()["id"], headers=HEADERS, json={
            "name": "Wrong kind", "revision": 1,
        }).status_code == 404
        update = admin.put(target, headers=HEADERS, json={
            "name": "Engineering team", "revision": 1, "member_ids": [],
        })
        assert update.status_code == 200
        assert update.json()["member_ids"] == [] and update.json()["revision"] == 2
        assert admin.put(target, headers=HEADERS, json={
            **payload, "revision": 1,
        }).status_code == 409
        role_update = admin.put(path + "/role/" + role.json()["id"], headers=HEADERS, json={
            "name": "Reader", "revision": 1, "permissions": ["project.view"],
        })
        assert role_update.status_code == 200
        assert role_update.json()["permissions"] == ["project.view"]
        assert member.get("/api/v1/auth/me").json()["is_admin"] is False
        assert member.get(path + "/role").status_code == 403
    with psycopg.connect(database) as conn:
        events = conn.execute("""
            SELECT actor_id, before_data, after_data FROM access_audit_event
            ORDER BY occurred_at
        """).fetchall()
        assert len(events) == 4 and all(event[0] == actor.id for event in events)
        assert events[0][1] is None
        assert events[2][1]["member_ids"] == [member_id]
        assert events[2][2]["member_ids"] == []
        assert PASSWORD not in str(events)


def test_access_unknown_revision(database: str) -> None:
    migrate_access(database)
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO redai_access_schema_revision VALUES (99)")
    with pytest.raises(RuntimeError, match="Unknown access schema revision"):
        migrate_access(database)
