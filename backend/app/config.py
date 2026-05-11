import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    database_url: str
    jwt_secret: str
    s3_endpoint_internal: str
    s3_endpoint_public: str
    s3_region: str
    s3_bucket: str
    s3_access_key: str
    s3_secret_key: str
    cors_origins: list[str]
    seed_operator_email: str
    seed_operator_password: str

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            database_url=os.environ.get(
                "DATABASE_URL",
                "postgresql+psycopg2://panels:panels@localhost:5432/panels",
            ),
            jwt_secret=os.environ.get("JWT_SECRET", "dev-change-me"),
            s3_endpoint_internal=os.environ.get("S3_ENDPOINT_INTERNAL", "http://localhost:9000"),
            s3_endpoint_public=os.environ.get("S3_ENDPOINT_PUBLIC", "http://localhost:9000"),
            s3_region=os.environ.get("S3_REGION", "us-east-1"),
            s3_bucket=os.environ.get("S3_BUCKET", "panels"),
            s3_access_key=os.environ.get("S3_ACCESS_KEY", "minio"),
            s3_secret_key=os.environ.get("S3_SECRET_KEY", "minio12345"),
            cors_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")],
            seed_operator_email=os.environ.get("SEED_OPERATOR_EMAIL", "ops@example.com"),
            seed_operator_password=os.environ.get("SEED_OPERATOR_PASSWORD", "opspass123"),
        )
