import io

from fastapi import APIRouter, Depends, HTTPException
from PIL import Image
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_owned_job
from ..models import JobStatus, Photo, User
from ..services import get_storage

router = APIRouter(prefix="/api/jobs", tags=["photos"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


class PresignBody(BaseModel):
    filename: str | None = "photo.jpg"
    content_type: str | None = "image/jpeg"


@router.post("/{job_id}/photos/presign")
def presign(
    job_id: int,
    body: PresignBody,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Register a photo row, return a URL the browser PUTs the file to.

    In local-storage mode the URL points to /api/uploads/<key> (HMAC-signed).
    In S3 mode it's a real S3 presigned PUT. The frontend doesn't care which.
    """
    job = get_owned_job(job_id, db, user)
    if job.status not in {JobStatus.DRAFT.value, JobStatus.UPLOADED.value, JobStatus.ARRANGING.value}:
        raise HTTPException(400, f"cannot add photos in status {job.status}")
    filename = (body.filename or "").strip() or "photo.jpg"
    content_type = (body.content_type or "image/jpeg").strip().lower()
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(400, f"unsupported type {content_type}; allowed: {sorted(ALLOWED_TYPES)}")
    storage = get_storage()
    key = storage.make_object_key(job_id, filename)
    photo = Photo(
        job_id=job_id,
        object_key=key,
        filename=filename,
        content_type=content_type,
        uploaded=False,
    )
    db.add(photo)
    db.commit()
    db.refresh(photo)
    up = storage.upload_url(key, content_type)
    return {"photo": photo.to_dict(), **up}


@router.post("/{job_id}/photos/{photo_id}/complete")
def complete(
    job_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    photo = db.get(Photo, photo_id)
    if not photo or photo.job_id != job.id:
        raise HTTPException(404, "photo not found")
    storage = get_storage()
    head = storage.head(photo.object_key)
    if head is None:
        raise HTTPException(400, "upload not found in storage")
    photo.bytes = head.get("ContentLength")
    photo.uploaded = True
    try:
        data = storage.get_bytes(photo.object_key)
        with Image.open(io.BytesIO(data)) as img:
            photo.width_px, photo.height_px = img.size
    except Exception:
        pass
    if job.status == JobStatus.DRAFT.value:
        job.status = JobStatus.UPLOADED.value
    db.commit()
    db.refresh(photo)
    return {"photo": photo.to_dict()}


@router.get("/{job_id}/photos")
def list_photos(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    storage = get_storage()
    photos = db.scalars(select(Photo).filter_by(job_id=job.id)).all()
    out = []
    for p in photos:
        d = p.to_dict()
        if p.uploaded:
            d["url"] = storage.download_url(p.object_key)
        out.append(d)
    return {"photos": out}


@router.delete("/{job_id}/photos/{photo_id}")
def delete_photo(
    job_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    if job.status not in {JobStatus.DRAFT.value, JobStatus.UPLOADED.value, JobStatus.ARRANGING.value}:
        raise HTTPException(400, f"cannot delete photos in status {job.status}")
    photo = db.get(Photo, photo_id)
    if not photo or photo.job_id != job.id:
        raise HTTPException(404, "photo not found")
    db.delete(photo)
    db.commit()
    return {"ok": True}
