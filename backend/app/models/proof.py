from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Text

from ..db import Base


class Proof(Base):
    __tablename__ = "proofs"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    approved_at = Column(DateTime)
    changes_requested_at = Column(DateTime)
    notes = Column(Text)

    def to_dict(self):
        return {
            "id": self.id,
            "job_id": self.job_id,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "changes_requested_at": self.changes_requested_at.isoformat() if self.changes_requested_at else None,
            "notes": self.notes,
        }
