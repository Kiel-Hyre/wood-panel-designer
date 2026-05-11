from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_owned_job
from ..models import CanvasSize, JobStatus, Panel, Photo, User

router = APIRouter(prefix="/api/jobs", tags=["layouts"])


class PanelBody(BaseModel):
    id: int | None = None
    canvas_size_id: int | None = None
    photo_id: int | None = None
    x_mm: float | None = 0
    y_mm: float | None = 0
    rotation_deg: float | None = 0
    z: int | None = None
    label: str | None = None


class LayoutBody(BaseModel):
    panels: list[PanelBody] = []


def _ensure_editable(job, user):
    if user.role == "operator":
        return
    if job.submitted_at is not None:
        raise HTTPException(423, "layout is read-only because the job is submitted for review")
    if job.status == JobStatus.PROOFING.value:
        raise HTTPException(423, "layout is read-only while a proof is under review")
    if job.status in {JobStatus.APPROVED.value, JobStatus.PRINTED.value, JobStatus.SHIPPED.value}:
        raise HTTPException(423, "layout is locked after approval")


@router.get("/{job_id}/layout")
def get_layout(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    panels = db.scalars(
        select(Panel).filter_by(job_id=job.id).order_by(Panel.z, Panel.id)
    ).all()
    return {
        "panels": [p.to_dict() for p in panels],
        "wall_width_mm": job.wall_width_mm,
        "wall_height_mm": job.wall_height_mm,
        "status": job.status,
    }


@router.put("/{job_id}/layout")
def replace_layout(
    job_id: int,
    body: LayoutBody,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Replace the full panel list in a single autosave call."""
    job = get_owned_job(job_id, db, user)
    _ensure_editable(job, user)
    new_panels: list[Panel] = []
    for idx, p in enumerate(body.panels):
        if p.canvas_size_id is None:
            raise HTTPException(400, f"panel[{idx}]: canvas_size_id required")
        cs = db.get(CanvasSize, int(p.canvas_size_id))
        if cs is None:
            raise HTTPException(400, f"panel[{idx}]: canvas size {p.canvas_size_id} not found")
        if p.photo_id is not None:
            ph = db.get(Photo, int(p.photo_id))
            if ph is None or ph.job_id != job.id:
                raise HTTPException(400, f"panel[{idx}]: photo {p.photo_id} not in this job")
        try:
            x = float(p.x_mm or 0)
            y = float(p.y_mm or 0)
            rot = float(p.rotation_deg or 0)
            z = int(p.z if p.z is not None else idx)
        except (TypeError, ValueError):
            raise HTTPException(400, f"panel[{idx}]: numeric fields must be numbers")
        new_panels.append(Panel(
            job_id=job.id,
            canvas_size_id=cs.id,
            photo_id=int(p.photo_id) if p.photo_id is not None else None,
            x_mm=x, y_mm=y, rotation_deg=rot, z=z,
            label=(p.label or None),
        ))
    for old in db.scalars(select(Panel).filter_by(job_id=job.id)).all():
        db.delete(old)
    db.flush()
    for np in new_panels:
        db.add(np)
    if user.role == "customer" and job.status == JobStatus.UPLOADED.value and new_panels:
        job.status = JobStatus.ARRANGING.value
    db.commit()
    panels = db.scalars(
        select(Panel).filter_by(job_id=job.id).order_by(Panel.z, Panel.id)
    ).all()
    return {"panels": [p.to_dict() for p in panels], "status": job.status}
