"""Exercise the local S3 contract without using any provider-specific API."""
import os
import time
import uuid

import boto3
from botocore import UNSIGNED
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


def main() -> None:
    endpoint = os.getenv("S3_ENDPOINT", "http://127.0.0.1:8333")
    bucket = os.getenv("S3_BUCKET", "redai-attachments")
    config = Config(
        signature_version="s3v4",
        s3={"addressing_style": "path"},
        connect_timeout=3,
        read_timeout=5,
        retries={"total_max_attempts": 1},
    )
    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="us-east-1",
        aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"],
        config=config,
    )
    deadline = time.monotonic() + 90
    while True:
        try:
            client.head_bucket(Bucket=bucket)
            break
        except (BotoCoreError, ClientError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)

    key = f"foundation-smoke/{uuid.uuid4()}"
    payload = b"RedAI S3 foundation smoke test"
    anonymous = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="us-east-1",
        config=config.merge(Config(signature_version=UNSIGNED)),
    )
    try:
        client.put_object(Bucket=bucket, Key=key, Body=payload)
        assert client.get_object(Bucket=bucket, Key=key)["Body"].read() == payload
        assert client.head_object(Bucket=bucket, Key=key)["ContentLength"] == len(payload)
        try:
            anonymous.get_object(Bucket=bucket, Key=key)
        except ClientError as error:
            assert error.response["ResponseMetadata"]["HTTPStatusCode"] in (401, 403)
        else:
            raise AssertionError("Anonymous S3 read unexpectedly succeeded")
    finally:
        client.delete_object(Bucket=bucket, Key=key)
    try:
        client.head_object(Bucket=bucket, Key=key)
    except ClientError as error:
        assert error.response["ResponseMetadata"]["HTTPStatusCode"] == 404
    else:
        raise AssertionError("Deleted S3 object is still visible")
    print("S3 smoke passed: signed PUT/GET/HEAD/DELETE and anonymous read denied")


if __name__ == "__main__":
    main()
