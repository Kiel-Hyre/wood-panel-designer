import io

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, get_owned_job, require_operator
from ..models import JobStatus, Proof, User
from ..services.pdf_template import build_reference_sheet_pdf, build_tiled_template_pdf

router = APIRouter(prefix="/api/jobs", tags=["proofs"])


@router.post("/{job_id}/proof/send", dependencies=[Depends(require_operator)])
def send_proof(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    if job.status != JobStatus.ARRANGING.value:
        raise HTTPException(
            400,
            f"cannot send proof from status {job.status}; a proof is already out or the job is locked",
        )
    proof = Proof(job_id=job.id)
    db.add(proof)
    job.status = JobStatus.PROOFING.value
    job.submitted_at = None
    db.commit()
    db.refresh(proof)
    db.refresh(job)
    return {"proof": proof.to_dict(), "job": job.to_dict()}


@router.get("/{job_id}/template.pdf")
def template_pdf(
    job_id: int,
    skip_empty: bool = Query(False),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    buf = io.BytesIO()
    build_tiled_template_pdf(job, buf, skip_empty=skip_empty)
    suffix = "-compact" if skip_empty else ""
    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="job-{job.id}-template-1to1{suffix}.pdf"'},
    )


@router.get("/{job_id}/reference.pdf")
def reference_pdf(
    job_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    job = get_owned_job(job_id, db, user)
    buf = io.BytesIO()
    build_reference_sheet_pdf(job, buf)
    return Response(
        content=buf.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="job-{job.id}-reference.pdf"'},
    )
