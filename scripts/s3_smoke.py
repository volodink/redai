"""Exercise the local S3 contract without using any provider-specific API."""
import os
import subprocess
import urllib.request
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
    advanced_contract(client, anonymous)



def advanced_contract(client, anonymous) -> None:
    """Use a fresh disposable bucket; never change the attachment bucket policy."""
    bucket = f"redai-contract-{uuid.uuid4().hex}"
    client.create_bucket(Bucket=bucket)
    upload_id = None
    try:
        client.put_bucket_versioning(
            Bucket=bucket, VersioningConfiguration={"Status": "Enabled"}
        )
        assert client.get_bucket_versioning(Bucket=bucket)["Status"] == "Enabled"
        key = "versioned-object"
        first = client.put_object(Bucket=bucket, Key=key, Body=b"first")["VersionId"]
        second = client.put_object(Bucket=bucket, Key=key, Body=b"second")["VersionId"]
        assert first != second and first != "null" and second != "null"
        assert client.get_object(Bucket=bucket, Key=key, VersionId=first)["Body"].read() == b"first"
        assert client.get_object(Bucket=bucket, Key=key)["Body"].read() == b"second"

        signed = client.generate_presigned_url(
            "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=60
        )
        with urllib.request.urlopen(signed, timeout=10) as response:
            assert response.read() == b"second"
        try:
            anonymous.get_object(Bucket=bucket, Key=key)
        except ClientError as error:
            assert error.response["ResponseMetadata"]["HTTPStatusCode"] in (401, 403)
        else:
            raise AssertionError("Anonymous read succeeded")

        multipart_key = "multipart-object"
        parts = [b"a" * (5 * 1024 * 1024), b"b" * 1024]
        upload_id = client.create_multipart_upload(
            Bucket=bucket, Key=multipart_key
        )["UploadId"]
        completed = []
        for number, payload in enumerate(parts, 1):
            result = client.upload_part(
                Bucket=bucket, Key=multipart_key, UploadId=upload_id,
                PartNumber=number, Body=payload,
            )
            completed.append({"PartNumber": number, "ETag": result["ETag"]})
        client.complete_multipart_upload(
            Bucket=bucket, Key=multipart_key, UploadId=upload_id,
            MultipartUpload={"Parts": completed},
        )
        upload_id = None
        assert client.get_object(Bucket=bucket, Key=multipart_key)["Body"].read() == b"".join(parts)
        if os.getenv("REDAI_S3_TEST_RESTART") == "true":
            # Explicitly opted-in by CI only; never restart an external endpoint.
            assert os.getenv("S3_ENDPOINT", "http://127.0.0.1:8333") == "http://127.0.0.1:8333"
            subprocess.run(["docker", "compose", "restart", "s3"], check=True, timeout=60)
            deadline = time.monotonic() + 90
            while True:
                try:
                    assert client.get_object(Bucket=bucket, Key=key)["Body"].read() == b"second"
                    break
                except (BotoCoreError, ClientError):
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(2)
            assert client.get_object(Bucket=bucket, Key=key, VersionId=first)["Body"].read() == b"first"
        print("S3 advanced contract passed: versioning, multipart, presigned GET")
    finally:
        if upload_id is not None:
            client.abort_multipart_upload(
                Bucket=bucket, Key="multipart-object", UploadId=upload_id
            )
        # All versions and delete markers must be removed before deleting the test bucket.
        paginator = client.get_paginator("list_object_versions")
        for page in paginator.paginate(Bucket=bucket):
            for entry in page.get("Versions", []) + page.get("DeleteMarkers", []):
                client.delete_object(
                    Bucket=bucket, Key=entry["Key"], VersionId=entry["VersionId"]
                )
        client.delete_bucket(Bucket=bucket)


if __name__ == "__main__":
    main()
