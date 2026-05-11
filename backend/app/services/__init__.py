from functools import lru_cache

from ..config import get_config


@lru_cache(maxsize=1)
def get_storage():
    cfg = get_config()
    if cfg.storage_backend == "s3":
        from .storage_s3 import S3Storage
        return S3Storage(cfg)
    from .storage_local import LocalStorage
    return LocalStorage(cfg)
