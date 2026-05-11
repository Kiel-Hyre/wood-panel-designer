from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import get_config
from .db import get_db
from .models import Job, User

bearer_scheme = HTTPBearer(auto_error=False)


def create_token(user_id: int) -> str:
    cfg = get_config()
    payload = {
        "sub": str(user_id),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, cfg.jwt_secret, algorithm="HS256")


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="not authenticated")
    try:
        payload = jwt.decode(creds.credentials, get_config().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid token")
    uid = payload.get("sub")
    user = db.get(User, int(uid)) if uid is not None else None
    if user is None:
        raise HTTPException(status_code=403, detail="user not found")
    return user


def require_operator(user: User = Depends(get_current_user)) -> User:
    if user.role != "operator":
        raise HTTPException(status_code=403, detail="operator required")
    return user


def get_owned_job(job_id: int, db: Session, user: User) -> Job:
    """Helper called from inside routes (not a FastAPI dependency)."""
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="not found")
    if user.role != "operator" and job.customer_id != user.id:
        raise HTTPException(status_code=403, detail="forbidden")
    return job
