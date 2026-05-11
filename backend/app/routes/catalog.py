from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_operator
from ..models import CanvasSize, HolePosition, User

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


class CreateSizeBody(BaseModel):
    name: str | None = None
    width_mm: int
    height_mm: int
    thickness_mm: int | None = 20
    price_cents: int | None = 0
    active: bool | None = True


class UpdateSizeBody(BaseModel):
    name: str | None = None
    width_mm: int | None = None
    height_mm: int | None = None
    thickness_mm: int | None = None
    price_cents: int | None = None
    active: bool | None = None


class HoleBody(BaseModel):
    label: str | None = "hole"
    x_mm: float
    y_mm: float


class HolesBody(BaseModel):
    holes: list[HoleBody] = []


@router.get("")
def list_sizes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(CanvasSize).order_by(CanvasSize.width_mm, CanvasSize.height_mm)
    if user.role != "operator":
        stmt = stmt.filter_by(active=True)
    sizes = db.scalars(stmt).all()
    return {"sizes": [s.to_dict() for s in sizes]}


@router.post("", dependencies=[Depends(require_operator)])
def create_size(body: CreateSizeBody, db: Session = Depends(get_db)):
    cs = CanvasSize(
        name=(body.name or "").strip() or "Untitled",
        width_mm=int(body.width_mm),
        height_mm=int(body.height_mm),
        thickness_mm=int(body.thickness_mm or 20),
        price_cents=int(body.price_cents or 0),
        active=bool(body.active if body.active is not None else True),
    )
    db.add(cs)
    db.commit()
    db.refresh(cs)
    return {"size": cs.to_dict()}


@router.patch("/{size_id}", dependencies=[Depends(require_operator)])
def update_size(
    size_id: int,
    body: UpdateSizeBody,
    db: Session = Depends(get_db),
):
    cs = db.get(CanvasSize, size_id)
    if not cs:
        raise HTTPException(404, "not found")
    data = body.model_dump(exclude_unset=True)
    if "name" in data:
        cs.name = (data["name"] or "").strip() or cs.name
    for k in ("width_mm", "height_mm", "thickness_mm", "price_cents"):
        if k in data:
            setattr(cs, k, int(data[k]))
    if "active" in data:
        cs.active = bool(data["active"])
    db.commit()
    db.refresh(cs)
    return {"size": cs.to_dict()}


@router.delete("/{size_id}", dependencies=[Depends(require_operator)])
def deactivate_size(size_id: int, db: Session = Depends(get_db)):
    cs = db.get(CanvasSize, size_id)
    if not cs:
        raise HTTPException(404, "not found")
    cs.active = False
    db.commit()
    db.refresh(cs)
    return {"size": cs.to_dict()}


@router.put("/{size_id}/holes", dependencies=[Depends(require_operator)])
def replace_holes(size_id: int, body: HolesBody, db: Session = Depends(get_db)):
    cs = db.get(CanvasSize, size_id)
    if not cs:
        raise HTTPException(404, "not found")
    new_holes: list[HolePosition] = []
    for h in body.holes:
        x = float(h.x_mm)
        y = float(h.y_mm)
        if x < 0 or x > cs.width_mm or y < 0 or y > cs.height_mm:
            raise HTTPException(400, f"hole ({x}, {y}) outside panel {cs.width_mm}x{cs.height_mm}")
        label = (h.label or "hole").strip() or "hole"
        new_holes.append(HolePosition(canvas_size_id=cs.id, label=label, x_mm=x, y_mm=y))
    for old in list(cs.holes):
        db.delete(old)
    db.flush()
    for nh in new_holes:
        db.add(nh)
    db.commit()
    db.refresh(cs)
    return {"size": cs.to_dict()}
