from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from ..db import Base


class Panel(Base):
    """A placed canvas on the wall.

    Position is the panel's TOP-LEFT in wall coordinates (mm, origin top-left).
    Rotation is in degrees, clockwise, around the panel's CENTRE.
    Width/height are catalog dimensions (the panel does not deform).
    """

    __tablename__ = "panels"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)
    canvas_size_id = Column(Integer, ForeignKey("canvas_sizes.id"), nullable=False)
    photo_id = Column(Integer, ForeignKey("photos.id"))

    x_mm = Column(Float, nullable=False, default=0.0)
    y_mm = Column(Float, nullable=False, default=0.0)
    rotation_deg = Column(Float, nullable=False, default=0.0)
    z = Column(Integer, nullable=False, default=0)
    label = Column(String(64))

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    canvas_size = relationship("CanvasSize")
    photo = relationship("Photo")

    def to_dict(self):
        return {
            "id": self.id,
            "canvas_size_id": self.canvas_size_id,
            "photo_id": self.photo_id,
            "x_mm": self.x_mm,
            "y_mm": self.y_mm,
            "rotation_deg": self.rotation_deg,
            "z": self.z,
            "label": self.label,
            "width_mm": self.canvas_size.width_mm if self.canvas_size else None,
            "height_mm": self.canvas_size.height_mm if self.canvas_size else None,
        }
