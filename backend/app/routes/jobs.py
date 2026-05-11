from datetime import datetime
from flask import Blueprint, jsonify, request
from ..extensions import db
from ..models import Job, JobStatus, Photo
from ._helpers import current_user, get_owned_job, err

bp = Blueprint("jobs", __name__)


@bp.get("")
def list_jobs():
    user = current_user()
    if user.role == "operator":
        jobs = Job.query.order_by(Job.updated_at.desc()).all()
    else:
        jobs = Job.query.filter_by(customer_id=user.id).order_by(Job.updated_at.desc()).all()
    return jsonify({"jobs": [j.to_dict() for j in jobs]})


@bp.post("")
def create_job():
    user = current_user()
    if user.role != "customer":
        return err("only customers create jobs", 403)
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    try:
        w = int(data.get("wall_width_mm"))
        h = int(data.get("wall_height_mm"))
    except (TypeError, ValueError):
        return err("wall_width_mm and wall_height_mm must be integers (mm)")
    if not title:
        return err("title required")
    if w < 200 or h < 200 or w > 20000 or h > 20000:
        return err("wall dimensions must be between 200 mm and 20000 mm")
    job = Job(customer_id=user.id, title=title, wall_width_mm=w, wall_height_mm=h, status=JobStatus.DRAFT.value)
    db.session.add(job)
    db.session.commit()
    return jsonify({"job": job.to_dict()})


@bp.get("/<int:job_id>")
def get_job(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    return jsonify({"job": job.to_dict()})


@bp.patch("/<int:job_id>")
def update_job(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    data = request.get_json(silent=True) or {}
    if "title" in data:
        job.title = (data["title"] or "").strip() or job.title
    if "wall_width_mm" in data:
        job.wall_width_mm = int(data["wall_width_mm"])
    if "wall_height_mm" in data:
        job.wall_height_mm = int(data["wall_height_mm"])
    db.session.commit()
    return jsonify({"job": job.to_dict()})


@bp.post("/<int:job_id>/submit")
def submit_for_review(job_id: int):
    """Customer hands the job off to the operator.

    Requires at least one uploaded photo and at least one placed panel.
    Sets job.submitted_at, which locks the customer's editor until the
    operator either sends a proof (-> PROOFING) or sends it back
    (-> back-to-arranging clears submitted_at).
    """
    user = current_user()
    job = get_owned_job(job_id, user)
    if user.role != "customer":
        return err("only customers submit jobs", 403)
    if job.status not in {JobStatus.DRAFT.value, JobStatus.UPLOADED.value, JobStatus.ARRANGING.value}:
        return err(f"cannot submit from status {job.status}")
    uploaded_photos = [p for p in job.photos if p.uploaded]
    if not uploaded_photos:
        return err("upload at least one photo before submitting")
    if not job.panels:
        return err("place at least one photo on the wall before submitting")
    # Advance status to ARRANGING (operator's queue) regardless of where we came from.
    if job.status != JobStatus.ARRANGING.value:
        if job.status == JobStatus.DRAFT.value:
            job.status = JobStatus.UPLOADED.value
        if job.status == JobStatus.UPLOADED.value:
            job.status = JobStatus.ARRANGING.value
    job.submitted_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"job": job.to_dict()})


@bp.post("/<int:job_id>/request-changes")
def request_changes(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    if user.role != "customer":
        return err("only customers request changes", 403)
    if job.status != JobStatus.PROOFING.value:
        return err("can only request changes during PROOFING")
    job.status = JobStatus.ARRANGING.value
    job.submitted_at = None
    if job.proofs:
        job.proofs[-1].changes_requested_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"job": job.to_dict()})


@bp.post("/<int:job_id>/approve")
def approve(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    if user.role != "customer":
        return err("only customers approve", 403)
    if job.status != JobStatus.PROOFING.value:
        return err("can only approve during PROOFING")
    job.status = JobStatus.APPROVED.value
    if job.proofs:
        job.proofs[-1].approved_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"job": job.to_dict()})
