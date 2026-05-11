from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import require_operator
from ..models import Job, JobStatus

router = APIRouter(prefix="/api/operator", tags=["operator"], dependencies=[Depends(require_operator)])


@router.get("/pipeline")
def pipeline(db: Session = Depends(get_db)):
    jobs = db.scalars(select(Job).order_by(Job.updated_at.desc())).all()
    out: dict[str, list] = {s.value: [] for s in JobStatus}
    for j in jobs:
        out.setdefault(j.status, []).append(j.to_dict())
    return {"pipeline": out}


def _set_status(db: Session, job: Job, target: JobStatus):
    if not job.can_transition_to(target):
        raise HTTPException(400, f"invalid transition {job.status} -> {target.value}")
    job.status = target.value
    db.commit()
    db.refresh(job)


def _get_or_404(db: Session, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "not found")
    return job


@router.post("/jobs/{job_id}/mark-printed")
def mark_printed(job_id: int, db: Session = Depends(get_db)):
    job = _get_or_404(db, job_id)
    _set_status(db, job, JobStatus.PRINTED)
    return {"job": job.to_dict()}


@router.post("/jobs/{job_id}/mark-shipped")
def mark_shipped(job_id: int, db: Session = Depends(get_db)):
    job = _get_or_404(db, job_id)
    _set_status(db, job, JobStatus.SHIPPED)
    return {"job": job.to_dict()}


@router.post("/jobs/{job_id}/back-to-arranging")
def back_to_arranging(job_id: int, db: Session = Depends(get_db)):
    """Operator hands the job back to the customer to keep editing.

    Allowed from PROOFING (rewind after proof was sent), or from
    ARRANGING with submitted_at set (operator received a submission and
    wants the customer to revise before proofing).
    """
    job = _get_or_404(db, job_id)
    if job.status == JobStatus.PROOFING.value:
        job.status = JobStatus.ARRANGING.value
        job.submitted_at = None
        db.commit()
        db.refresh(job)
        return {"job": job.to_dict()}
    if job.status == JobStatus.ARRANGING.value and job.submitted_at is not None:
        job.submitted_at = None
        db.commit()
        db.refresh(job)
        return {"job": job.to_dict()}
    raise HTTPException(400, "only allowed from PROOFING, or from ARRANGING after customer submitted")
