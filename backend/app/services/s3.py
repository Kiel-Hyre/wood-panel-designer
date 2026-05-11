import uuid
from urllib.parse import urlparse, urlunparse
import boto3
from botocore.client import Config as BotoConfig
from flask import current_app


def _internal_client():
    cfg = current_app.config["APP_CONFIG"]
    return boto3.client(
        "s3",
        endpoint_url=cfg.s3_endpoint_internal,
        region_name=cfg.s3_region,
        aws_access_key_id=cfg.s3_access_key,
        aws_secret_access_key=cfg.s3_secret_key,
        config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def _public_client():
    cfg = current_app.config["APP_CONFIG"]
    return boto3.client(
        "s3",
        endpoint_url=cfg.s3_endpoint_public,
        region_name=cfg.s3_region,
        aws_access_key_id=cfg.s3_access_key,
        aws_secret_access_key=cfg.s3_secret_key,
        config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def bucket() -> str:
    return current_app.config["APP_CONFIG"].s3_bucket


def make_object_key(job_id: int, filename: str) -> str:
    safe = filename.replace("/", "_").replace("\\", "_")
    return f"jobs/{job_id}/photos/{uuid.uuid4().hex}/{safe}"


def presign_put(object_key: str, content_type: str, expires: int = 3600) -> str:
    """Presigned URL the browser PUTs directly to. Uses the public endpoint."""
    client = _public_client()
    return client.generate_presigned_url(
        ClientMethod="put_object",
        Params={
            "Bucket": bucket(),
            "Key": object_key,
            "ContentType": content_type,
        },
        ExpiresIn=expires,
        HttpMethod="PUT",
    )


def presign_get(object_key: str, expires: int = 3600) -> str:
    client = _public_client()
    return client.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": bucket(), "Key": object_key},
        ExpiresIn=expires,
        HttpMethod="GET",
    )


def head_object(object_key: str) -> dict | None:
    client = _internal_client()
    try:
        return client.head_object(Bucket=bucket(), Key=object_key)
    except client.exceptions.ClientError:
        return None


def get_bytes(object_key: str) -> bytes:
    client = _internal_client()
    obj = client.get_object(Bucket=bucket(), Key=object_key)
    return obj["Body"].read()


def put_bytes(object_key: str, data: bytes, content_type: str) -> None:
    client = _internal_client()
    client.put_object(Bucket=bucket(), Key=object_key, Body=data, ContentType=content_type)


def ensure_bucket():
    """Idempotently create the bucket; runs at startup."""
    client = _internal_client()
    try:
        client.head_bucket(Bucket=bucket())
    except client.exceptions.ClientError:
        client.create_bucket(Bucket=bucket())
