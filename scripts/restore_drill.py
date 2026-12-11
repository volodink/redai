"""Disposable local-only PostgreSQL/S3 logical backup and restore drill."""
import hashlib
import json
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


def pg(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "postgres", *args],
        input=data, capture_output=True, check=True, timeout=60,
    ).stdout


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    if os.getenv("REDAI_DISPOSABLE_RESTORE_DRILL") != "true":
        raise RuntimeError("Run only against an explicitly disposable local Compose stack")
    started = time.monotonic()
    suffix = uuid.uuid4().hex[:16]
    source_db = f"drill_src_{suffix}"
    target_db = f"drill_dst_{suffix}"
    source_bucket = f"redai-drill-src-{suffix}"
    target_bucket = f"redai-drill-dst-{suffix}"
    client = boto3.client(
        "s3", endpoint_url="http://127.0.0.1:8333", region_name="us-east-1",
        aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"],
        config=Config(
            signature_version="s3v4", s3={"addressing_style": "path"},
            connect_timeout=3, read_timeout=5,
            retries={"total_max_attempts": 1},
        ),
    )
    deadline = time.monotonic() + 90
    while True:
        try:
            client.list_buckets()
            break
        except (BotoCoreError, ClientError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)

    key = "synthetic-attachment"
    payload = b"RedAI synthetic recovery fixture"
    digest = sha(payload)
    databases: list[str] = []
    buckets: list[str] = []
    try:
        for db in (source_db, target_db):
            pg("createdb", "-U", "redai", db)
            databases.append(db)
        for bucket in (source_bucket, target_bucket):
            client.create_bucket(Bucket=bucket)
            buckets.append(bucket)

        # No writes occur during this snapshot; there is no real application schema yet.
        client.put_object(Bucket=source_bucket, Key=key, Body=payload)
        pg("psql", "-U", "redai", "-d", source_db, "-v", "ON_ERROR_STOP=1", "-c",
           "CREATE TABLE attachment_fixture (object_key text PRIMARY KEY, sha256 text NOT NULL);"
           f"INSERT INTO attachment_fixture VALUES ('{key}', '{digest}');")
        with tempfile.TemporaryDirectory(prefix="redai-restore-drill-") as directory:
            root = Path(directory)
            dump = root / "database.dump"
            obj = root / "object.bin"
            manifest = root / "manifest.json"
            dump.write_bytes(pg("pg_dump", "-U", "redai", "-Fc", source_db))
            obj.write_bytes(client.get_object(Bucket=source_bucket, Key=key)["Body"].read())
            manifest.write_text(json.dumps({
                "key": key, "object_sha256": sha(obj.read_bytes()),
                "dump_sha256": sha(dump.read_bytes()),
            }), encoding="utf-8")
            metadata = json.loads(manifest.read_text(encoding="utf-8"))
            assert sha(dump.read_bytes()) == metadata["dump_sha256"]
            assert sha(obj.read_bytes()) == metadata["object_sha256"] == digest
            restore_started = time.monotonic()
            pg("pg_restore", "-U", "redai", "-d", target_db, "--exit-on-error",
               data=dump.read_bytes())
            client.put_object(Bucket=target_bucket, Key=key, Body=obj.read_bytes())
            restored = client.get_object(Bucket=target_bucket, Key=key)["Body"].read()
            row = pg("psql", "-U", "redai", "-d", target_db, "-At",
                     "-c", "SELECT object_key || ':' || sha256 FROM attachment_fixture")
            assert row.decode().strip() == f"{key}:{sha(restored)}"
            assert restored == payload
            print(f"Verified logical fixture restore in {time.monotonic()-restore_started:.2f}s")
        print(f"Completed synthetic backup/restore drill in {time.monotonic()-started:.2f}s")
    finally:
        for bucket in reversed(buckets):
            client.delete_object(Bucket=bucket, Key=key)
            client.delete_bucket(Bucket=bucket)
        for db in reversed(databases):
            pg("dropdb", "-U", "redai", db)


if __name__ == "__main__":
    main()
