"""Geometry primitives for wall layouts.

ALL measurements are in millimetres. The data model has no pixels.

Coordinate conventions
----------------------
- Wall frame: origin at wall top-left, +x right, +y down. Units = mm.
- Panel-local frame: origin at the panel's top-left when the panel is
  unrotated, +x right, +y down. Units = mm.
- Rotation is in degrees, CLOCKWISE (matches screen-down +y convention),
  applied around the PANEL'S CENTRE.

A panel is fully described by:
    (x_mm, y_mm)        # top-left in wall coords BEFORE rotation
    width_mm, height_mm # catalog dimensions
    rotation_deg        # clockwise rotation around the panel centre

The rotation pivot is the panel's CENTRE in wall coordinates:
    pivot = (x_mm + width_mm/2, y_mm + height_mm/2)

To map a hole at local (hx, hy) to wall coords:
    1. Add the panel top-left:           p = (x + hx, y + hy)
    2. Rotate p around the panel centre by rotation_deg clockwise.

This module is covered by unit tests in tests/test_geometry.py. Drilling
holes in the wrong wall is not a recoverable failure -- DO NOT modify
without re-running and extending those tests.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    x: float
    y: float

    def __iter__(self):
        yield self.x
        yield self.y


@dataclass(frozen=True)
class PanelPlacement:
    x_mm: float
    y_mm: float
    width_mm: float
    height_mm: float
    rotation_deg: float = 0.0

    @property
    def centre(self) -> Point:
        return Point(self.x_mm + self.width_mm / 2.0, self.y_mm + self.height_mm / 2.0)


def rotate_point_cw(p: Point, pivot: Point, angle_deg: float) -> Point:
    """Rotate p around pivot by angle_deg CLOCKWISE.

    Screen-down +y means a clockwise rotation maps
    (1, 0) -> (cos t, sin t),
    (0, 1) -> (-sin t, cos t).
    """
    t = math.radians(angle_deg)
    c, s = math.cos(t), math.sin(t)
    dx, dy = p.x - pivot.x, p.y - pivot.y
    return Point(pivot.x + c * dx - s * dy, pivot.y + s * dx + c * dy)


def panel_local_to_wall(panel: PanelPlacement, local: Point) -> Point:
    """Map a point in the panel's local frame (mm, top-left origin) to wall mm."""
    pre = Point(panel.x_mm + local.x, panel.y_mm + local.y)
    if panel.rotation_deg == 0.0:
        return pre
    return rotate_point_cw(pre, panel.centre, panel.rotation_deg)


def panel_corners_wall(panel: PanelPlacement) -> list[Point]:
    """Return the four corners of the panel in wall coords, in TL/TR/BR/BL order."""
    corners_local = [
        Point(0.0, 0.0),
        Point(panel.width_mm, 0.0),
        Point(panel.width_mm, panel.height_mm),
        Point(0.0, panel.height_mm),
    ]
    return [panel_local_to_wall(panel, c) for c in corners_local]


def hole_positions_wall(panel: PanelPlacement, local_holes: list[Point]) -> list[Point]:
    return [panel_local_to_wall(panel, h) for h in local_holes]


# ---------------------------------------------------------------------------
# Page tiling for the 1:1 hanging template
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PageSizeMM:
    width_mm: float
    height_mm: float


# ISO A-series and US Letter, in mm. PDFs are emitted at exact mm sizes.
A4 = PageSizeMM(210.0, 297.0)
A3 = PageSizeMM(297.0, 420.0)
LETTER = PageSizeMM(215.9, 279.4)


@dataclass(frozen=True)
class Tile:
    col: int
    row: int
    x_mm: float  # wall-coord origin of this tile's printable area (top-left)
    y_mm: float
    width_mm: float
    height_mm: float
    page_width_mm: float
    page_height_mm: float
    margin_mm: float


def tile_wall(
    wall_width_mm: float,
    wall_height_mm: float,
    page: PageSizeMM,
    margin_mm: float = 10.0,
) -> list[Tile]:
    """Split a wall into A4/A3/Letter page tiles, including a non-printable margin.

    The printable area per page is (page_w - 2*margin) by (page_h - 2*margin).
    Tiles cover the whole wall with crop marks at every tile corner.
    """
    pw = page.width_mm - 2 * margin_mm
    ph = page.height_mm - 2 * margin_mm
    if pw <= 0 or ph <= 0:
        raise ValueError("Margins exceed page size")

    cols = max(1, math.ceil(wall_width_mm / pw))
    rows = max(1, math.ceil(wall_height_mm / ph))

    tiles: list[Tile] = []
    for r in range(rows):
        for c in range(cols):
            tiles.append(
                Tile(
                    col=c,
                    row=r,
                    x_mm=c * pw,
                    y_mm=r * ph,
                    width_mm=pw,
                    height_mm=ph,
                    page_width_mm=page.width_mm,
                    page_height_mm=page.height_mm,
                    margin_mm=margin_mm,
                )
            )
    return tiles


def clip_segment_to_rect(
    p1: Point, p2: Point, x0: float, y0: float, x1: float, y1: float
) -> tuple[Point, Point] | None:
    """Liang-Barsky clipping of a segment against an axis-aligned rect."""
    dx = p2.x - p1.x
    dy = p2.y - p1.y
    p = [-dx, dx, -dy, dy]
    q = [p1.x - x0, x1 - p1.x, p1.y - y0, y1 - p1.y]
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0:
                return None
        else:
            t = qi / pi
            if pi < 0:
                if t > u2:
                    return None
                if t > u1:
                    u1 = t
            else:
                if t < u1:
                    return None
                if t < u2:
                    u2 = t
    return (
        Point(p1.x + u1 * dx, p1.y + u1 * dy),
        Point(p1.x + u2 * dx, p1.y + u2 * dy),
    )


def panel_edges_clipped_to_tile(panel: PanelPlacement, tile: Tile) -> list[tuple[Point, Point]]:
    """Return the visible portions of panel edges within a tile's wall-coord area.

    Coordinates are still in wall mm; convert to page mm by subtracting (tile.x, tile.y).
    """
    corners = panel_corners_wall(panel)
    edges = [(corners[i], corners[(i + 1) % 4]) for i in range(4)]
    out: list[tuple[Point, Point]] = []
    for a, b in edges:
        clipped = clip_segment_to_rect(
            a, b, tile.x_mm, tile.y_mm, tile.x_mm + tile.width_mm, tile.y_mm + tile.height_mm
        )
        if clipped is not None:
            out.append(clipped)
    return out


def hole_in_tile(point_wall: Point, tile: Tile) -> bool:
    return (
        tile.x_mm <= point_wall.x <= tile.x_mm + tile.width_mm
        and tile.y_mm <= point_wall.y <= tile.y_mm + tile.height_mm
    )


# Default fallback hole for sizes without configured holes:
# one centred horizontally, 50 mm from the top edge.
def fallback_hole(width_mm: float, height_mm: float) -> Point:
    return Point(width_mm / 2.0, 50.0)
