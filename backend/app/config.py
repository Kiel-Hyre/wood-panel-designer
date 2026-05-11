import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Config:
    database_url: str
    jwt_secret: str
    storage_backend: str            # "local" or "s3"
    local_upload_root: str
    s3_endpoint_internal: str
    s3_endpoint_public: str
    s3_region: str
    s3_bucket: str
    s3_access_key: str
    s3_secret_key: str
    cors_origins: list[str]
    seed_operator_email: str
    seed_operator_password: str
    static_root: str                # path to built frontend (dist/)

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            database_url=os.environ.get("DATABASE_URL", "sqlite:///./data/app.db"),
            jwt_secret=os.environ.get("JWT_SECRET", "dev-change-me"),
            storage_backend=os.environ.get("STORAGE_BACKEND", "local").lower(),
            local_upload_root=os.environ.get("LOCAL_UPLOAD_ROOT", "./data/uploads"),
            s3_endpoint_internal=os.environ.get("S3_ENDPOINT_INTERNAL", "http://localhost:9000"),
            s3_endpoint_public=os.environ.get("S3_ENDPOINT_PUBLIC", "http://localhost:9000"),
            s3_region=os.environ.get("S3_REGION", "us-east-1"),
            s3_bucket=os.environ.get("S3_BUCKET", "panels"),
            s3_access_key=os.environ.get("S3_ACCESS_KEY", "minio"),
            s3_secret_key=os.environ.get("S3_SECRET_KEY", "minio12345"),
            cors_origins=[
                o.strip()
                for o in os.environ.get("CORS_ORIGINS", "http://localhost:8000,http://localhost:5173").split(",")
                if o.strip()
            ],
            seed_operator_email=os.environ.get("SEED_OPERATOR_EMAIL", "ops@example.com"),
            seed_operator_password=os.environ.get("SEED_OPERATOR_PASSWORD", "opspass123"),
            static_root=os.environ.get("STATIC_ROOT", "./frontend_dist"),
        )


@lru_cache(maxsize=1)
def get_config() -> Config:
    return Config.from_env()
