"""Local identity application service; no HTTP or MCP dependencies."""
import hashlib
import re
import secrets
import time
from dataclasses import dataclass
from threading import BoundedSemaphore
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

SESSION_SECONDS = 8 * 60 * 60
# OWASP scrypt alternative: N=2^15, r=8, p=3 (32 MiB per computation).
_KDF_SLOTS = BoundedSemaphore(2)
_DUMMY_HASH = "scrypt-v1:" + "00" * 16 + ":" + "00" * 32
_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")


class InvalidIdentity(ValueError):
    """Invalid provisioning input."""


class LoginThrottled(Exception):
    """An authentication budget or local KDF capacity was exhausted."""


@dataclass(frozen=True)
class User:
    id: UUID
    email: str
    display_name: str
    is_admin: bool


@dataclass(frozen=True, repr=False)
class Login:
    user: User
    token: str


def new_id() -> UUID:
    """RFC 9562 UUIDv7: timestamp, version, variant and random bits."""
    milliseconds = time.time_ns() // 1_000_000
    return UUID(int=(
        (milliseconds << 80) | (7 << 76) | (secrets.randbits(12) << 64)
        | (2 << 62) | secrets.randbits(62)
    ))


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if (
        len(email) > 254 or not email.isascii()
        or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email)
        or any(ord(char) < 33 or ord(char) > 126 for char in email)
    ):
        raise InvalidIdentity("Invalid email")
    return email


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=2**15, r=8, p=3,
        maxmem=64 * 1024 * 1024, dklen=32,
    )


def hash_password(password: str) -> str:
    if not 15 <= len(password) <= 256:
        raise InvalidIdentity("Password must contain 15 to 256 characters")
    salt = secrets.token_bytes(16)
    return f"scrypt-v1:{salt.hex()}:{_derive(password, salt).hex()}"


def hash_password_bounded(password: str) -> str:
    if not _KDF_SLOTS.acquire(blocking=False):
        raise LoginThrottled
    try:
        return hash_password(password)
    finally:
        _KDF_SLOTS.release()


def password_matches(password: str, encoded: str) -> bool:
    if not 1 <= len(password) <= 256:
        return False
    try:
        version, salt_hex, digest_hex = encoded.split(":")
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
        if version != "scrypt-v1" or len(salt) != 16 or len(expected) != 32:
            return False
        return secrets.compare_digest(_derive(password, salt), expected)
    except (ValueError, UnicodeError):
        return False


def token_digest(token: str) -> bytes | None:
    # Tokens are 256-bit random values, not passwords.
    if not _TOKEN_PATTERN.fullmatch(token):
        return None
    return hashlib.sha256(token.encode("ascii")).digest()


# The first additive migration is packaged with the application image.
_MIGRATION_1 = (
    """
    CREATE TABLE identity_user (
        id uuid PRIMARY KEY,
        email text UNIQUE NOT NULL,
        display_name text NOT NULL,
        password_hash text NOT NULL,
        is_active boolean NOT NULL DEFAULT true,
        is_admin boolean NOT NULL DEFAULT false,
        created_at timestamptz NOT NULL DEFAULT now(),
        CHECK (length(email) BETWEEN 1 AND 254),
        CHECK (length(display_name) BETWEEN 1 AND 100)
    )
    """,
    """
    CREATE TABLE identity_session (
        token_hash bytea PRIMARY KEY CHECK (octet_length(token_hash) = 32),
        user_id uuid NOT NULL REFERENCES identity_user(id) ON DELETE CASCADE,
        created_at timestamptz NOT NULL DEFAULT now(),
        expires_at timestamptz NOT NULL,
        revoked_at timestamptz
    )
    """,
    "CREATE INDEX identity_session_user_idx ON identity_session(user_id)",
    """
    CREATE TABLE identity_login_budget (
        bucket text NOT NULL,
        window_start timestamptz NOT NULL,
        attempts integer NOT NULL CHECK (attempts > 0),
        PRIMARY KEY (bucket, window_start)
    )
    """,
    """
    CREATE TABLE identity_audit_event (
        id uuid PRIMARY KEY,
        actor_id uuid REFERENCES identity_user(id) ON DELETE SET NULL,
        event_type text NOT NULL CHECK (
            event_type IN ('local_admin_created', 'login_succeeded',
                           'login_failed', 'logout')
        ),
        channel text NOT NULL CHECK (channel IN ('cli', 'rest')),
        occurred_at timestamptz NOT NULL DEFAULT now()
    )
    """,
)


def migrate(database_url: str) -> None:
    """Transactional, idempotent and serialized; unknown revision fails closed."""
    with psycopg.connect(database_url, connect_timeout=5) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(728341901)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS redai_schema_revision (
                revision integer PRIMARY KEY,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        rows = conn.execute(
            "SELECT revision FROM redai_schema_revision ORDER BY revision"
        ).fetchall()
        if rows == [(1,)]:
            return
        if rows:
            raise RuntimeError("Unknown schema revision")
        for statement in _MIGRATION_1:
            conn.execute(statement)
        conn.execute("INSERT INTO redai_schema_revision(revision) VALUES (1)")


class IdentityService:
    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def create_admin(self, email: str, name: str, password: str) -> User:
        email = normalize_email(email)
        name = name.strip()
        if not 1 <= len(name) <= 100:
            raise InvalidIdentity("Display name must contain 1 to 100 characters")
        encoded = hash_password(password)
        user = User(new_id(), email, name, True)
        with psycopg.connect(self._database_url, connect_timeout=5) as conn:
            conn.execute(
                """
                INSERT INTO identity_user(id, email, display_name, password_hash, is_admin)
                VALUES (%s, %s, %s, %s, true)
                """,
                (user.id, user.email, user.display_name, encoded),
            )
            conn.execute(
                """
                INSERT INTO identity_audit_event(id, actor_id, event_type, channel)
                VALUES (%s, %s, 'local_admin_created', 'cli')
                """,
                (new_id(), user.id),
            )
        return user

    def _reserve_attempt(self, email: str) -> None:
        # Atomic budgets shared by all API processes; global budget also limits
        # storage amplification from arbitrary email addresses. No forwarded IP trust.
        account = hashlib.sha256(email.encode("utf-8")).hexdigest()
        with psycopg.connect(self._database_url, connect_timeout=5) as conn:
            global_allowed = conn.execute(
                """
                INSERT INTO identity_login_budget(bucket, window_start, attempts)
                VALUES ('global', date_trunc('minute', now()), 1)
                ON CONFLICT (bucket, window_start) DO UPDATE
                SET attempts = identity_login_budget.attempts + 1
                WHERE identity_login_budget.attempts < 30
                RETURNING attempts
                """
            ).fetchone()
            if global_allowed is None:
                raise LoginThrottled
            conn.execute(
                "DELETE FROM identity_login_budget "
                "WHERE window_start < now() - interval '10 minutes'"
            )
            account_allowed = conn.execute(
                """
                INSERT INTO identity_login_budget(bucket, window_start, attempts)
                VALUES (%s, date_trunc('hour', now())
                    + (extract(minute FROM now())::int / 5) * interval '5 minutes', 1)
                ON CONFLICT (bucket, window_start) DO UPDATE
                SET attempts = identity_login_budget.attempts + 1
                WHERE identity_login_budget.attempts < 5
                RETURNING attempts
                """,
                (account,),
            ).fetchone()
            # Commit the global reservation even when the account limit is hit.
        if account_allowed is None:
            raise LoginThrottled

    def login(self, email: str, password: str) -> Login | None:
        try:
            canonical = normalize_email(email)
        except InvalidIdentity:
            canonical = ""
        if not _KDF_SLOTS.acquire(blocking=False):
            raise LoginThrottled
        try:
            self._reserve_attempt(canonical)
            with psycopg.connect(
                self._database_url, connect_timeout=5, row_factory=dict_row
            ) as conn:
                row = conn.execute(
                    """
                    SELECT id, email, display_name, password_hash, is_active, is_admin
                    FROM identity_user WHERE email = %s FOR UPDATE
                    """,
                    (canonical,),
                ).fetchone()
                encoded = row["password_hash"] if row is not None else _DUMMY_HASH
                valid = password_matches(password, encoded)
                if row is None or not valid or not row["is_active"]:
                    conn.execute(
                        """
                        INSERT INTO identity_audit_event(id, event_type, channel)
                        VALUES (%s, 'login_failed', 'rest')
                        """,
                        (new_id(),),
                    )
                    return None
                user = User(row["id"], row["email"], row["display_name"], row["is_admin"])
                token = secrets.token_urlsafe(32)
                digest = token_digest(token)
                conn.execute(
                    """
                    INSERT INTO identity_session(token_hash, user_id, expires_at)
                    VALUES (%s, %s, now() + %s * interval '1 second')
                    """,
                    (digest, user.id, SESSION_SECONDS),
                )
                conn.execute(
                    """
                    INSERT INTO identity_audit_event(id, actor_id, event_type, channel)
                    VALUES (%s, %s, 'login_succeeded', 'rest')
                    """,
                    (new_id(), user.id),
                )
                return Login(user, token)
        finally:
            _KDF_SLOTS.release()

    def principal(self, token: str) -> User | None:
        digest = token_digest(token)
        if digest is None:
            return None
        with psycopg.connect(
            self._database_url, connect_timeout=5, row_factory=dict_row
        ) as conn:
            row = conn.execute(
                """
                SELECT u.id, u.email, u.display_name, u.is_admin
                FROM identity_session s JOIN identity_user u ON u.id = s.user_id
                WHERE s.token_hash = %s AND s.revoked_at IS NULL
                    AND s.expires_at > now() AND u.is_active
                """,
                (digest,),
            ).fetchone()
            if row is None:
                return None
            return User(row["id"], row["email"], row["display_name"], row["is_admin"])

    def logout(self, token: str) -> None:
        digest = token_digest(token)
        if digest is None:
            return
        with psycopg.connect(self._database_url, connect_timeout=5) as conn:
            row = conn.execute(
                """
                UPDATE identity_session SET revoked_at = now()
                WHERE token_hash = %s AND revoked_at IS NULL RETURNING user_id
                """,
                (digest,),
            ).fetchone()
            if row is not None:
                conn.execute(
                    """
                    INSERT INTO identity_audit_event(id, actor_id, event_type, channel)
                    VALUES (%s, %s, 'logout', 'rest')
                    """,
                    (new_id(), row[0]),
                )
