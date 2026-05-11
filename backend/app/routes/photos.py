import io
from flask import Blueprint, jsonify, request
from PIL import Image
from ..extensions import db
from ..models import Photo, JobStatus
from ..services import s3
from ._helpers import current_user, get_owned_job, err

bp = Blueprint("photos", __name__)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


@bp.post("/<int:job_id>/photos/presign")
def presign(job_id: int):
    """Customer calls this to register a photo and get a presigned PUT URL.

    Frontend then PUTs the file directly to object storage. After upload it
    calls /complete to mark the row uploaded and (optionally) record dims.
    """
    user = current_user()
    job = get_owned_job(job_id, user)
    if job.status not in {JobStatus.DRAFT.value, JobStatus.UPLOADED.value, JobStatus.ARRANGING.value}:
        return err(f"cannot add photos in status {job.status}")
    data = request.get_json(silent=True) or {}
    filename = (data.get("filename") or "").strip() or "photo.jpg"
    content_type = (data.get("content_type") or "image/jpeg").strip().lower()
    if content_type not in ALLOWED_TYPES:
        return err(f"unsupported type {content_type}; allowed: {sorted(ALLOWED_TYPES)}")
    key = s3.make_object_key(job_id, filename)
    photo = Photo(
        job_id=job_id,
        object_key=key,
        filename=filename,
        content_type=content_type,
        uploaded=False,
    )
    db.session.add(photo)
    db.session.commit()
    url = s3.presign_put(key, content_type)
    return jsonify({"photo": photo.to_dict(), "url": url, "method": "PUT", "headers": {"Content-Type": content_type}})


@bp.post("/<int:job_id>/photos/<int:photo_id>/complete")
def complete(job_id: int, photo_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    photo = Photo.query.get(photo_id)
    if not photo or photo.job_id != job.id:
        return err("photo not found", 404)
    head = s3.head_object(photo.object_key)
    if head is None:
        return err("upload not found in storage", 400)
    photo.bytes = head.get("ContentLength")
    photo.uploaded = True
    # Read dimensions for downstream sizing (best-effort).
    try:
        data = s3.get_bytes(photo.object_key)
        with Image.open(io.BytesIO(data)) as img:
            photo.width_px, photo.height_px = img.size
    except Exception:
        pass
    if job.status == JobStatus.DRAFT.value:
        job.status = JobStatus.UPLOADED.value
    db.session.commit()
    return jsonify({"photo": photo.to_dict()})


@bp.get("/<int:job_id>/photos")
def list_photos(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    out = []
    for p in job.photos:
        d = p.to_dict()
        if p.uploaded:
            d["url"] = s3.presign_get(p.object_key)
        out.append(d)
    return jsonify({"photos": out})


@bp.delete("/<int:job_id>/photos/<int:photo_id>")
def delete_photo(job_id: int, photo_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    if job.status not in {JobStatus.DRAFT.value, JobStatus.UPLOADED.value, JobStatus.ARRANGING.value}:
        return err(f"cannot delete photos in status {job.status}")
    photo = Photo.query.get(photo_id)
    if not photo or photo.job_id != job.id:
        return err("photo not found", 404)
    db.session.delete(photo)
    db.session.commit()
    return jsonify({"ok": True})
