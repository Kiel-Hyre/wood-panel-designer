"""Storage backend interface used by photo/upload routes and exports.

Two implementations live next to this file:
- LocalStorage:  files on disk, HMAC-signed PUT/GET URLs handled by uploads route.
- S3Storage:     real presigned URLs against S3 / MinIO / R2 / any S3-compatible.

Switch with STORAGE_BACKEND=local|s3 (env var).
"""
from __future__ import annotations

from typing import Protocol


class Storage(Protocol):
    def make_object_key(self, job_id: int, filename: str) -> str: ...

    def upload_url(self, object_key: str, content_type: str, expires: int = 3600) -> dict:
        """Return {"url": str, "method": "PUT", "headers": dict} for browser PUT."""
        ...

    def download_url(self, object_key: str, expires: int = 3600) -> str: ...

    def head(self, object_key: str) -> dict | None:
        """None if missing; dict with ContentLength when present."""
        ...

    def get_bytes(self, object_key: str) -> bytes: ...

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None: ...

    def ensure_ready(self) -> None:
        """Idempotently create the bucket / directory at startup."""
        ...
