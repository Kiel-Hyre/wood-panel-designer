from flask import Blueprint, jsonify, request, send_file
from ..extensions import db
from ..models import Proof, JobStatus
from ..services.pdf_template import build_tiled_template_pdf, build_reference_sheet_pdf
from ._helpers import current_user, get_owned_job, operator_required, err
import io

bp = Blueprint("proofs", __name__)


@bp.post("/<int:job_id>/proof/send")
@operator_required
def send_proof(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    if job.status != JobStatus.ARRANGING.value:
        return err(f"cannot send proof from status {job.status}; a proof is already out or the job is locked")
    proof = Proof(job_id=job.id)
    db.session.add(proof)
    job.status = JobStatus.PROOFING.value
    job.submitted_at = None
    db.session.commit()
    return jsonify({"proof": proof.to_dict(), "job": job.to_dict()})


@bp.get("/<int:job_id>/template.pdf")
def template_pdf(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    skip_empty = request.args.get("skip_empty", "").lower() in {"1", "true", "yes"}
    buf = io.BytesIO()
    build_tiled_template_pdf(job, buf, skip_empty=skip_empty)
    buf.seek(0)
    suffix = "-compact" if skip_empty else ""
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name=f"job-{job.id}-template-1to1{suffix}.pdf")


@bp.get("/<int:job_id>/reference.pdf")
def reference_pdf(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    buf = io.BytesIO()
    build_reference_sheet_pdf(job, buf)
    buf.seek(0)
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name=f"job-{job.id}-reference.pdf")
