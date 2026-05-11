"""Smoke test that the PDF builder produces non-empty output and that
hole/tile coordinate math is consistent with geometry.py.
"""
import io
from types import SimpleNamespace
from app.services.geometry import PanelPlacement, panel_local_to_wall, Point
from app.services.pdf_template import build_tiled_template_pdf, build_reference_sheet_pdf


def _fake_job(panels):
    return SimpleNamespace(
        id=1,
        title="test",
        wall_width_mm=1200,
        wall_height_mm=900,
        panels=panels,
    )


def _fake_panel(x, y, w, h, rot, holes):
    cs = SimpleNamespace(
        width_mm=w, height_mm=h, name=f"{w}x{h}",
        holes=[SimpleNamespace(label=lab, x_mm=hx, y_mm=hy) for lab, hx, hy in holes],
    )
    return SimpleNamespace(
        x_mm=x, y_mm=y, rotation_deg=rot, z=0, id=1, label="P1",
        canvas_size=cs, photo=None,
    )


def test_template_pdf_writes_bytes():
    panels = [_fake_panel(100, 100, 400, 300, 0, [("top", 200, 50)])]
    buf = io.BytesIO()
    build_tiled_template_pdf(_fake_job(panels), buf)
    data = buf.getvalue()
    assert data.startswith(b"%PDF")
    assert len(data) > 2000


def test_reference_pdf_writes_bytes():
    panels = [_fake_panel(50, 50, 600, 400, 30, [("dring-l", 100, 60), ("dring-r", 500, 60)])]
    buf = io.BytesIO()
    build_reference_sheet_pdf(_fake_job(panels), buf)
    data = buf.getvalue()
    assert data.startswith(b"%PDF")


def test_hole_through_rotation_is_consistent():
    pp = PanelPlacement(x_mm=200, y_mm=100, width_mm=400, height_mm=300, rotation_deg=15)
    # Distance from local-to-wall is preserved relative to the panel centre.
    local = Point(100, 80)
    wall = panel_local_to_wall(pp, local)
    centre = pp.centre
    import math
    r_local = math.hypot(local.x - 200, local.y - 150)
    r_wall = math.hypot(wall.x - centre.x, wall.y - centre.y)
    assert abs(r_local - r_wall) < 1e-6
