from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import User
from ..services.demo import build_demo_job

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.post("/seed")
def seed_demo(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Create a fully populated demo job for the signed-in customer."""
    if user.role != "customer":
        raise HTTPException(403, "only customers can seed a demo job")
    job = build_demo_job(db, user.id)
    return {"job": job.to_dict()}
