import io
from flask import Blueprint, jsonify, send_file
from ..models import JobStatus
from ..services.print_master import build_print_master_zip
from ._helpers import current_user, get_owned_job, operator_required, err

bp = Blueprint("exports", __name__)


@bp.get("/<int:job_id>/print-master.zip")
@operator_required
def print_master(job_id: int):
    user = current_user()
    job = get_owned_job(job_id, user)
    if job.status not in {JobStatus.APPROVED.value, JobStatus.PRINTED.value, JobStatus.SHIPPED.value}:
        return err("print master is only available once a job is approved", 400)
    buf = io.BytesIO()
    build_print_master_zip(job, buf)
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True,
                     download_name=f"job-{job.id}-print-master.zip")
