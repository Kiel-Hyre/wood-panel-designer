from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_owned_job
from ..models import Job, JobStatus, User

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


class CreateJobBody(BaseModel):
    title: str | None = None
    wall_width_mm: int | None = None
    wall_height_mm: int | None = None


class UpdateJobBody(BaseModel):
    title: str | None = None
    wall_width_mm: int | None = None
    wall_height_mm: int | None = None


@router.get("")
def list_jobs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Job).order_by(Job.updated_at.desc())
    if user.role != "operator":
        stmt = stmt.filter_by(customer_id=user.id)
    jobs = db.scalars(stmt).all()
    return {"jobs": [j.to_dict() for j in jobs]}


@router.post("")
def create_job(
    body: CreateJobBody,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != "customer":
        raise HTTPException(403, "only customers create jobs")
    title = (body.title or "").strip()
    if not title:
        raise HTTPException(400, "title required")
    try:
        w = int(body.wall_width_mm)
        h = int(body.wall_height_mm)
    except (TypeError, ValueError):
        raise HTTPException(400, "wall_width_mm and wall_height_mm must be integers (mm)")
    if w < 200 or h < 200 or w > 20000 or h > 20000:
        raise HTTPException(400, "wall dimensions must be between 200 mm and 20000 mm")
    job = Job(
        customer_id=user.id,
        title=title,
        wall_width_mm=w,
        wall_height_mm=h,
        status=JobStatus.DRAFT.value,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"job": job.to_dict()}


@router.get("/{job_id}")
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    return {"job": job.to_dict()}


@router.patch("/{job_id}")
def update_job(
    job_id: int,
    body: UpdateJobBody,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    data = body.model_dump(exclude_unset=True)
    if "title" in data:
        job.title = (data["title"] or "").strip() or job.title
    if "wall_width_mm" in data:
        job.wall_width_mm = int(data["wall_width_mm"])
    if "wall_height_mm" in data:
        job.wall_height_mm = int(data["wall_height_mm"])
    db.commit()
    db.refresh(job)
    return {"job": job.to_dict()}


@router.post("/{job_id}/submit")
def submit_for_review(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Customer hands the job off to the operator."""
    job = get_owned_job(job_id, db, user)
    if user.role != "customer":
        raise HTTPException(403, "only customers submit jobs")
    if job.status not in {JobStatus.DRAFT.value, JobStatus.UPLOADED.value, JobStatus.ARRANGING.value}:
        raise HTTPException(400, f"cannot submit from status {job.status}")
    uploaded_photos = [p for p in job.photos if p.uploaded]
    if not uploaded_photos:
        raise HTTPException(400, "upload at least one photo before submitting")
    if not job.panels:
        raise HTTPException(400, "place at least one photo on the wall before submitting")
    if job.status != JobStatus.ARRANGING.value:
        if job.status == JobStatus.DRAFT.value:
            job.status = JobStatus.UPLOADED.value
        if job.status == JobStatus.UPLOADED.value:
            job.status = JobStatus.ARRANGING.value
    job.submitted_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return {"job": job.to_dict()}


@router.post("/{job_id}/request-changes")
def request_changes(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    if user.role != "customer":
        raise HTTPException(403, "only customers request changes")
    if job.status != JobStatus.PROOFING.value:
        raise HTTPException(400, "can only request changes during PROOFING")
    job.status = JobStatus.ARRANGING.value
    job.submitted_at = None
    if job.proofs:
        job.proofs[-1].changes_requested_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return {"job": job.to_dict()}


@router.post("/{job_id}/approve")
def approve(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    if user.role != "customer":
        raise HTTPException(403, "only customers approve")
    if job.status != JobStatus.PROOFING.value:
        raise HTTPException(400, "can only approve during PROOFING")
    job.status = JobStatus.APPROVED.value
    if job.proofs:
        job.proofs[-1].approved_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return {"job": job.to_dict()}
