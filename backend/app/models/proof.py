from datetime import datetime
from ..extensions import db


class Proof(db.Model):
    __tablename__ = "proofs"

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False, index=True)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    approved_at = db.Column(db.DateTime)
    changes_requested_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)

    def to_dict(self):
        return {
            "id": self.id,
            "job_id": self.job_id,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "changes_requested_at": self.changes_requested_at.isoformat() if self.changes_requested_at else None,
            "notes": self.notes,
        }
