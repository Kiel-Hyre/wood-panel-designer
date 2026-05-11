from datetime import datetime
from ..extensions import db


class CanvasSize(db.Model):
    __tablename__ = "canvas_sizes"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    width_mm = db.Column(db.Integer, nullable=False)
    height_mm = db.Column(db.Integer, nullable=False)
    thickness_mm = db.Column(db.Integer, nullable=False, default=20)
    price_cents = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    holes = db.relationship(
        "HolePosition", backref="canvas_size", cascade="all, delete-orphan", order_by="HolePosition.id"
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


class HolePosition(db.Model):
    """Hole position stored in MILLIMETRES relative to panel top-left.

    x_mm grows to the right, y_mm grows down. The canonical local frame.
    """

    __tablename__ = "hole_positions"

    id = db.Column(db.Integer, primary_key=True)
    canvas_size_id = db.Column(db.Integer, db.ForeignKey("canvas_sizes.id"), nullable=False, index=True)
    label = db.Column(db.String(120), nullable=False, default="hole")
    x_mm = db.Column(db.Float, nullable=False)
    y_mm = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "x_mm": self.x_mm,
            "y_mm": self.y_mm,
        }
