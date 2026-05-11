from flask import Blueprint, jsonify, request
from ..extensions import db
from ..models import Panel, CanvasSize, Photo, JobStatus
from ._helpers import current_user, get_owned_job, err

bp = Blueprint("layouts", __name__)


def _ensure_editable(job, user):
    """Customers cannot edit during PROOFING, after submission, or after approval."""
    if user.role == "operator":
        return None
    if job.submitted_at is not None:
        return err("layout is read-only because the job is submitted for review", 423)
    if job.status == JobStatus.PROOFING.value:
        return err("layout is read-only while a proof is under review", 423)
    if job.status in {JobStatus.APPROVED.value, JobStatus.PRINTED.value, JobStatus.SHIPPED.value}:
        return err("layout is locked after approval", 423)
    return None


@bp.get("/<int:job_id>/layout")
def get_layout(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    panels = Panel.query.filter_by(job_id=job.id).order_by(Panel.z, Panel.id).all()
    return jsonify({
        "panels": [p.to_dict() for p in panels],
        "wall_width_mm": job.wall_width_mm,
        "wall_height_mm": job.wall_height_mm,
        "status": job.status,
    })


@bp.put("/<int:job_id>/layout")
def replace_layout(job_id: int):
    """Replace the full panel list in a single autosave call.

    Body: {"panels": [{"id"?: int, "canvas_size_id": int, "photo_id"?: int,
                        "x_mm": float, "y_mm": float, "rotation_deg": float,
                        "z": int, "label"?: str}, ...]}
    """
    user = current_user()
    job = get_owned_job(job_id, user)
    block = _ensure_editable(job, user)
    if block:
        return block
    data = request.get_json(silent=True) or {}
    incoming = data.get("panels") or []
    new_panels: list[Panel] = []
    for idx, p in enumerate(incoming):
        try:
            cs_id = int(p["canvas_size_id"])
        except (KeyError, TypeError, ValueError):
            return err(f"panel[{idx}]: canvas_size_id required")
        cs = CanvasSize.query.get(cs_id)
        if cs is None:
            return err(f"panel[{idx}]: canvas size {cs_id} not found")
        photo_id = p.get("photo_id")
        if photo_id is not None:
            ph = Photo.query.get(int(photo_id))
            if ph is None or ph.job_id != job.id:
                return err(f"panel[{idx}]: photo {photo_id} not in this job")
        try:
            x = float(p.get("x_mm", 0))
            y = float(p.get("y_mm", 0))
            rot = float(p.get("rotation_deg", 0))
            z = int(p.get("z", idx))
        except (TypeError, ValueError):
            return err(f"panel[{idx}]: numeric fields must be numbers")
        new_panels.append(Panel(
            job_id=job.id,
            canvas_size_id=cs.id,
            photo_id=int(photo_id) if photo_id is not None else None,
            x_mm=x, y_mm=y, rotation_deg=rot, z=z,
            label=(p.get("label") or None),
        ))
    for old in Panel.query.filter_by(job_id=job.id).all():
        db.session.delete(old)
    db.session.flush()
    for np in new_panels:
        db.session.add(np)
    # Bump status when a customer starts arranging.
    if user.role == "customer" and job.status == JobStatus.UPLOADED.value and new_panels:
        job.status = JobStatus.ARRANGING.value
    db.session.commit()
    panels = Panel.query.filter_by(job_id=job.id).order_by(Panel.z, Panel.id).all()
    return jsonify({"panels": [p.to_dict() for p in panels], "status": job.status})
