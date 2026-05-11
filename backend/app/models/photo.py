from datetime import datetime
from ..extensions import db


class Photo(db.Model):
    __tablename__ = "photos"

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False, index=True)
    object_key = db.Column(db.String(512), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    content_type = db.Column(db.String(64), nullable=False)
    width_px = db.Column(db.Integer)
    height_px = db.Column(db.Integer)
    bytes = db.Column(db.BigInteger)
    uploaded = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "content_type": self.content_type,
            "object_key": self.object_key,
            "width_px": self.width_px,
            "height_px": self.height_px,
            "bytes": self.bytes,
            "uploaded": self.uploaded,
        }
