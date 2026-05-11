from flask import Blueprint, jsonify, request
from ..extensions import db
from ..models import CanvasSize, HolePosition
from ._helpers import current_user, operator_required, err

bp = Blueprint("catalog", __name__)


@bp.get("")
def list_sizes():
    user = current_user()
    q = CanvasSize.query.order_by(CanvasSize.width_mm, CanvasSize.height_mm)
    if user.role != "operator":
        q = q.filter_by(active=True)
    return jsonify({"sizes": [s.to_dict() for s in q.all()]})


@bp.post("")
@operator_required
def create_size():
    data = request.get_json(silent=True) or {}
    try:
        cs = CanvasSize(
            name=(data.get("name") or "").strip() or "Untitled",
            width_mm=int(data["width_mm"]),
            height_mm=int(data["height_mm"]),
            thickness_mm=int(data.get("thickness_mm") or 20),
            price_cents=int(data.get("price_cents") or 0),
            active=bool(data.get("active", True)),
        )
    except (KeyError, TypeError, ValueError):
        return err("invalid payload")
    db.session.add(cs)
    db.session.commit()
    return jsonify({"size": cs.to_dict()})


@bp.patch("/<int:size_id>")
@operator_required
def update_size(size_id: int):
    cs = CanvasSize.query.get(size_id)
    if not cs:
        return err("not found", 404)
    data = request.get_json(silent=True) or {}
    for k in ("name",):
        if k in data:
            setattr(cs, k, (data[k] or "").strip() or cs.name)
    for k in ("width_mm", "height_mm", "thickness_mm", "price_cents"):
        if k in data:
            setattr(cs, k, int(data[k]))
    if "active" in data:
        cs.active = bool(data["active"])
    db.session.commit()
    return jsonify({"size": cs.to_dict()})


@bp.delete("/<int:size_id>")
@operator_required
def deactivate_size(size_id: int):
    cs = CanvasSize.query.get(size_id)
    if not cs:
        return err("not found", 404)
    cs.active = False
    db.session.commit()
    return jsonify({"size": cs.to_dict()})


# ----- holes -----

@bp.put("/<int:size_id>/holes")
@operator_required
def replace_holes(size_id: int):
    """Replace the full hole set for a canvas size.

    Body: {"holes": [{"label": "...", "x_mm": .., "y_mm": ..}, ...]}
    Coordinates are mm relative to the panel top-left.
    """
    cs = CanvasSize.query.get(size_id)
    if not cs:
        return err("not found", 404)
    data = request.get_json(silent=True) or {}
    holes_in = data.get("holes") or []
    new_holes: list[HolePosition] = []
    for h in holes_in:
        try:
            x = float(h["x_mm"])
            y = float(h["y_mm"])
        except (KeyError, TypeError, ValueError):
            return err("each hole needs numeric x_mm and y_mm")
        if x < 0 or x > cs.width_mm or y < 0 or y > cs.height_mm:
            return err(f"hole ({x}, {y}) outside panel {cs.width_mm}x{cs.height_mm}")
        label = (h.get("label") or "hole").strip() or "hole"
        new_holes.append(HolePosition(canvas_size_id=cs.id, label=label, x_mm=x, y_mm=y))
    for old in list(cs.holes):
        db.session.delete(old)
    db.session.flush()
    for nh in new_holes:
        db.session.add(nh)
    db.session.commit()
    return jsonify({"size": cs.to_dict()})
