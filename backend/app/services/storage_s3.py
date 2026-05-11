import uuid

import boto3
from botocore.client import Config as BotoConfig

from ..config import Config


class S3Storage:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def _client(self, endpoint: str):
        return boto3.client(
            "s3",
            endpoint_url=endpoint,
            region_name=self.cfg.s3_region,
            aws_access_key_id=self.cfg.s3_access_key,
            aws_secret_access_key=self.cfg.s3_secret_key,
            config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    def _internal(self):
        return self._client(self.cfg.s3_endpoint_internal)

    def _public(self):
        return self._client(self.cfg.s3_endpoint_public)

    def ensure_ready(self) -> None:
        c = self._internal()
        try:
            c.head_bucket(Bucket=self.cfg.s3_bucket)
        except c.exceptions.ClientError:
            c.create_bucket(Bucket=self.cfg.s3_bucket)

    def make_object_key(self, job_id: int, filename: str) -> str:
        safe = filename.replace("/", "_").replace("\\", "_")
        return f"jobs/{job_id}/photos/{uuid.uuid4().hex}/{safe}"

    def upload_url(self, object_key: str, content_type: str, expires: int = 3600) -> dict:
        c = self._public()
        url = c.generate_presigned_url(
            ClientMethod="put_object",
            Params={"Bucket": self.cfg.s3_bucket, "Key": object_key, "ContentType": content_type},
            ExpiresIn=expires,
            HttpMethod="PUT",
        )
        return {"url": url, "method": "PUT", "headers": {"Content-Type": content_type}}

    def download_url(self, object_key: str, expires: int = 3600) -> str:
        c = self._public()
        return c.generate_presigned_url(
            ClientMethod="get_object",
            Params={"Bucket": self.cfg.s3_bucket, "Key": object_key},
            ExpiresIn=expires,
            HttpMethod="GET",
        )

    def head(self, object_key: str) -> dict | None:
        c = self._internal()
        try:
            return c.head_object(Bucket=self.cfg.s3_bucket, Key=object_key)
        except c.exceptions.ClientError:
            return None

    def get_bytes(self, object_key: str) -> bytes:
        c = self._internal()
        obj = c.get_object(Bucket=self.cfg.s3_bucket, Key=object_key)
        return obj["Body"].read()

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None:
        c = self._internal()
        c.put_object(Bucket=self.cfg.s3_bucket, Key=object_key, Body=data, ContentType=content_type)
