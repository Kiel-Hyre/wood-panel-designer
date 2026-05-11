from datetime import datetime
from flask import Blueprint, jsonify
from ..extensions import db
from ..models import Job, JobStatus
from ._helpers import operator_required

bp = Blueprint("operator", __name__)


@bp.get("/pipeline")
@operator_required
def pipeline():
    """All jobs grouped by status."""
    jobs = Job.query.order_by(Job.updated_at.desc()).all()
    out: dict[str, list] = {s.value: [] for s in JobStatus}
    for j in jobs:
        out.setdefault(j.status, []).append(j.to_dict())
    return jsonify({"pipeline": out})


def _set_status(job: Job, target: JobStatus):
    if not job.can_transition_to(target):
        from flask import abort
        abort(400, description=f"invalid transition {job.status} -> {target.value}")
    job.status = target.value
    db.session.commit()


@bp.post("/jobs/<int:job_id>/mark-printed")
@operator_required
def mark_printed(job_id: int):
    job = Job.query.get_or_404(job_id)
    _set_status(job, JobStatus.PRINTED)
    return jsonify({"job": job.to_dict()})


@bp.post("/jobs/<int:job_id>/mark-shipped")
@operator_required
def mark_shipped(job_id: int):
    job = Job.query.get_or_404(job_id)
    _set_status(job, JobStatus.SHIPPED)
    return jsonify({"job": job.to_dict()})


@bp.post("/jobs/<int:job_id>/back-to-arranging")
@operator_required
def back_to_arranging(job_id: int):
    """Operator hands the job back to the customer to keep editing.

    Allowed from PROOFING (rewind after proof was sent), or from
    ARRANGING with submitted_at set (operator received a submission and
    wants the customer to revise before proofing).
    """
    job = Job.query.get_or_404(job_id)
    if job.status == JobStatus.PROOFING.value:
        job.status = JobStatus.ARRANGING.value
        job.submitted_at = None
        db.session.commit()
        return jsonify({"job": job.to_dict()})
    if job.status == JobStatus.ARRANGING.value and job.submitted_at is not None:
        job.submitted_at = None
        db.session.commit()
        return jsonify({"job": job.to_dict()})
    from flask import abort
    abort(400, description="only allowed from PROOFING, or from ARRANGING after customer submitted")
