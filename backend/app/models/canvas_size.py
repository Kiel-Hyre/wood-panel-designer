from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from ..db import Base


class CanvasSize(Base):
    __tablename__ = "canvas_sizes"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    width_mm = Column(Integer, nullable=False)
    height_mm = Column(Integer, nullable=False)
    thickness_mm = Column(Integer, nullable=False, default=20)
    price_cents = Column(Integer, nullable=False, default=0)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    holes = relationship(
        "HolePosition",
        backref="canvas_size",
        cascade="all, delete-orphan",
        order_by="HolePosition.id",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "width_mm": self.width_mm,
            "height_mm": self.height_mm,
            "thickness_mm": self.thickness_mm,
            "price_cents": self.price_cents,
            "active": self.active,
            "holes": [h.to_dict() for h in self.holes],
        }


class HolePosition(Base):
    """Hole position stored in MILLIMETRES relative to panel top-left.

    x_mm grows to the right, y_mm grows down. The canonical local frame.
    """

    __tablename__ = "hole_positions"

    id = Column(Integer, primary_key=True)
    canvas_size_id = Column(Integer, ForeignKey("canvas_sizes.id"), nullable=False, index=True)
    label = Column(String(120), nullable=False, default="hole")
    x_mm = Column(Float, nullable=False)
    y_mm = Column(Float, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "x_mm": self.x_mm,
            "y_mm": self.y_mm,
        }
