import os
import secrets
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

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
