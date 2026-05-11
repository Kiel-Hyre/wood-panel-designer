from datetime import datetime
from enum import Enum
from ..extensions import db


class JobStatus(str, Enum):
    DRAFT = "DRAFT"
    UPLOADED = "UPLOADED"
    ARRANGING = "ARRANGING"
    PROOFING = "PROOFING"
    APPROVED = "APPROVED"
    PRINTED = "PRINTED"
    SHIPPED = "SHIPPED"


TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.DRAFT: {JobStatus.UPLOADED},
    JobStatus.UPLOADED: {JobStatus.ARRANGING, JobStatus.DRAFT},
    JobStatus.ARRANGING: {JobStatus.PROOFING, JobStatus.UPLOADED},
    JobStatus.PROOFING: {JobStatus.APPROVED, JobStatus.ARRANGING},
    JobStatus.APPROVED: {JobStatus.PRINTED},
    JobStatus.PRINTED: {JobStatus.SHIPPED},
    JobStatus.SHIPPED: set(),
}


class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    wall_width_mm = db.Column(db.Integer, nullable=False)
    wall_height_mm = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(16), nullable=False, default=JobStatus.DRAFT.value)
    submitted_at = db.Column(db.DateTime)  # customer submitted -> editor read-only until operator acts
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    customer = db.relationship("User", backref="jobs")
    photos = db.relationship("Photo", backref="job", cascade="all, delete-orphan", lazy="select")
    panels = db.relationship("Panel", backref="job", cascade="all, delete-orphan", lazy="select")
    proofs = db.relationship("Proof", backref="job", cascade="all, delete-orphan", lazy="select")

    def can_transition_to(self, new_status: JobStatus) -> bool:
        try:
            current = JobStatus(self.status)
        except ValueError:
            return False
        return new_status in TRANSITIONS.get(current, set())

    def to_dict(self):
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "title": self.title,
            "wall_width_mm": self.wall_width_mm,
            "wall_height_mm": self.wall_height_mm,
            "status": self.status,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
