import hashlib
import hmac
import time
import uuid
from pathlib import Path
from urllib.parse import urlencode

from ..config import Config


class LocalStorage:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.root = Path(cfg.local_upload_root)
        self.secret = cfg.jwt_secret.encode()

    def ensure_ready(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

    def make_object_key(self, job_id: int, filename: str) -> str:
        safe = filename.replace("/", "_").replace("\\", "_")
        return f"jobs/{job_id}/photos/{uuid.uuid4().hex}/{safe}"

    def path_for(self, object_key: str) -> Path:
        clean = object_key.replace("\\", "/").lstrip("/")
        if ".." in clean.split("/"):
            raise ValueError("invalid object key")
        return self.root / clean

    def _sign(self, action: str, object_key: str, exp: int) -> str:
        msg = f"{action}\n{object_key}\n{exp}".encode()
        return hmac.new(self.secret, msg, hashlib.sha256).hexdigest()

    def verify(self, action: str, object_key: str, exp: int, sig: str) -> bool:
        if exp < int(time.time()):
            return False
        expected = self._sign(action, object_key, exp)
        return hmac.compare_digest(expected, sig)

    def upload_url(self, object_key: str, content_type: str, expires: int = 3600) -> dict:
        exp = int(time.time()) + expires
        sig = self._sign("PUT", object_key, exp)
        qs = urlencode({"exp": exp, "sig": sig, "ct": content_type})
        return {
            "url": f"/api/uploads/{object_key}?{qs}",
            "method": "PUT",
            "headers": {"Content-Type": content_type},
        }

    def download_url(self, object_key: str, expires: int = 3600) -> str:
        exp = int(time.time()) + expires
        sig = self._sign("GET", object_key, exp)
        qs = urlencode({"exp": exp, "sig": sig})
        return f"/api/uploads/{object_key}?{qs}"

    def head(self, object_key: str) -> dict | None:
        try:
            st = self.path_for(object_key).stat()
        except FileNotFoundError:
            return None
        return {"ContentLength": st.st_size}

    def get_bytes(self, object_key: str) -> bytes:
        return self.path_for(object_key).read_bytes()

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None:
        p = self.path_for(object_key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
