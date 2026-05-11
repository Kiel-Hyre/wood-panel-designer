import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_owned_job, require_operator
from ..models import JobStatus, User
from ..services.print_master import build_print_master_zip

router = APIRouter(prefix="/api/jobs", tags=["exports"])


@router.get("/{job_id}/print-master.zip", dependencies=[Depends(require_operator)])
def print_master(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    if job.status not in {JobStatus.APPROVED.value, JobStatus.PRINTED.value, JobStatus.SHIPPED.value}:
        raise HTTPException(400, "print master is only available once a job is approved")
    buf = io.BytesIO()
    build_print_master_zip(job, buf)
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="job-{job.id}-print-master.zip"'},
    )
