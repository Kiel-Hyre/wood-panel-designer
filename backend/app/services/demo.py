"""One-click demo seeder: builds a fully populated job for the current customer
so a reviewer can see the wall editor with photos and panels without uploading.
"""
import io

from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import CanvasSize, Job, JobStatus, Panel, Photo
from . import get_storage


PALETTES = [
    [(255, 159, 64), (220, 50, 50)],     # warm sunset
    [(20, 130, 200), (10, 60, 120)],     # blue ocean
    [(70, 160, 90), (30, 100, 60)],      # forest
    [(186, 85, 211), (90, 40, 130)],     # purple haze
    [(240, 200, 60), (220, 130, 30)],    # gold
    [(60, 70, 90), (140, 150, 175)],     # slate
]


def _placeholder_jpeg(width: int, height: int, idx: int, label: str) -> bytes:
    top, bot = PALETTES[idx % len(PALETTES)]
    img = Image.new("RGB", (width, height), top)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top[0] * (1 - t) + bot[0] * t)
        g = int(top[1] * (1 - t) + bot[1] * t)
        b = int(top[2] * (1 - t) + bot[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    for r in (180, 120, 60):
        draw.ellipse(
            [(width // 2 - r, height // 2 - r), (width // 2 + r, height // 2 + r)],
            outline=(255, 255, 255, 80), width=4,
        )
    draw.text((width // 2, height // 2), label, fill=(255, 255, 255), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def build_demo_job(db: Session, customer_id: int) -> Job:
    """Creates a customer-owned demo job with placeholder photos and a layout."""
    storage = get_storage()

    job = Job(
        customer_id=customer_id,
        title="Demo: gallery wall",
        wall_width_mm=2000,
        wall_height_mm=1500,
        status=JobStatus.ARRANGING.value,
    )
    db.add(job)
    db.flush()

    photos: list[Photo] = []
    for i, name in enumerate(["sunset", "ocean", "forest", "lavender"]):
        data = _placeholder_jpeg(1200, 900, i, name.upper())
        key = storage.make_object_key(job.id, f"demo-{name}.jpg")
        storage.put_bytes(key, data, "image/jpeg")
        p = Photo(
            job_id=job.id,
            object_key=key,
            filename=f"demo-{name}.jpg",
            content_type="image/jpeg",
            width_px=1200, height_px=900,
            bytes=len(data),
            uploaded=True,
        )
        db.add(p)
        photos.append(p)
    db.flush()

    catalog = db.scalars(
        select(CanvasSize).filter_by(active=True).order_by(CanvasSize.width_mm)
    ).all()
    if not catalog:
        db.commit()
        return job

    def pick(target_w: int, target_h: int) -> CanvasSize:
        return min(catalog, key=lambda cs: (cs.width_mm - target_w) ** 2 + (cs.height_mm - target_h) ** 2)

    layout = [
        # (target_w, target_h, x_mm, y_mm, rot, photo_idx, label)
        (400, 400, 300, 200, 0, 0, "P1"),
        (600, 400, 800, 200, 0, 1, "P2"),
        (400, 300, 1500, 250, 0, 2, "P3"),
        (400, 400, 800, 700, 0, 3, "P4"),
    ]
    for i, (tw, th, x, y, rot, photo_idx, label) in enumerate(layout):
        cs = pick(tw, th)
        if photo_idx >= len(photos):
            continue
        panel = Panel(
            job_id=job.id,
            canvas_size_id=cs.id,
            photo_id=photos[photo_idx].id,
            x_mm=float(x), y_mm=float(y),
            rotation_deg=float(rot),
            z=i,
            label=label,
        )
        db.add(panel)
    db.commit()
    db.refresh(job)
    return job
