import math
import pytest
from app.services.geometry import (
    Point,
    PanelPlacement,
    rotate_point_cw,
    panel_local_to_wall,
    panel_corners_wall,
    hole_positions_wall,
    tile_wall,
    A4,
    LETTER,
    clip_segment_to_rect,
    hole_in_tile,
    fallback_hole,
)


def approx(a: Point, b: Point, tol: float = 1e-6) -> bool:
    return abs(a.x - b.x) <= tol and abs(a.y - b.y) <= tol


# ----- pure rotation -----------------------------------------------------

def test_rotate_zero_is_identity():
    p = Point(123.4, -55.0)
    assert approx(rotate_point_cw(p, Point(0, 0), 0.0), p)


def test_rotate_90_cw_about_origin():
    # +x axis rotates 90 deg clockwise to +y (screen-down convention)
    r = rotate_point_cw(Point(10, 0), Point(0, 0), 90.0)
    assert approx(r, Point(0, 10), 1e-9)


def test_rotate_180_about_origin():
    r = rotate_point_cw(Point(3, 4), Point(0, 0), 180.0)
    assert approx(r, Point(-3, -4), 1e-9)


def test_rotate_about_offset_pivot():
    r = rotate_point_cw(Point(2, 1), Point(1, 1), 90.0)
    assert approx(r, Point(1, 2), 1e-9)


# ----- panel-local to wall ------------------------------------------------

def test_unrotated_local_to_wall_is_translation():
    pp = PanelPlacement(x_mm=100, y_mm=200, width_mm=400, height_mm=300, rotation_deg=0)
    w = panel_local_to_wall(pp, Point(10, 20))
    assert approx(w, Point(110, 220))


def test_rotated_90_centre_invariant():
    # The panel centre should be invariant under any rotation around itself.
    pp = PanelPlacement(x_mm=100, y_mm=200, width_mm=400, height_mm=300, rotation_deg=90)
    centre_local = Point(pp.width_mm / 2, pp.height_mm / 2)
    w = panel_local_to_wall(pp, centre_local)
    assert approx(w, Point(300, 350), 1e-9)


def test_hole_top_centre_rotated_90_cw():
    # Hole at top-centre of a 400x300 panel placed at (100,200), rotated 90 deg CW.
    # Panel centre wall: (300, 350). Hole pre-rot wall: (300, 200).
    # Vector from centre: (0, -150). 90 CW (screen-down): (150, 0) -> (450, 350).
    pp = PanelPlacement(x_mm=100, y_mm=200, width_mm=400, height_mm=300, rotation_deg=90)
    w = panel_local_to_wall(pp, Point(200, 0))
    assert approx(w, Point(450, 350), 1e-9)


def test_hole_top_centre_rotated_minus_90():
    pp = PanelPlacement(x_mm=100, y_mm=200, width_mm=400, height_mm=300, rotation_deg=-90)
    w = panel_local_to_wall(pp, Point(200, 0))
    # (0,-150) under -90 CW = (-150, 0) -> (150, 350)
    assert approx(w, Point(150, 350), 1e-9)


def test_hole_180_rotation():
    pp = PanelPlacement(x_mm=0, y_mm=0, width_mm=400, height_mm=300, rotation_deg=180)
    # Hole at TL local (0,0) -> after 180 rot ends up at BR.
    w = panel_local_to_wall(pp, Point(0, 0))
    assert approx(w, Point(400, 300), 1e-9)


def test_corners_square_panel_45_deg():
    # 100x100 panel at (50,50), rotated 45 cw. Centre = (100,100).
    # The corner originally at (50,50) is at distance 50*sqrt(2) along (-1,-1)/sqrt(2)
    # from centre. After 45 cw, that vector becomes (0, -|v|).
    pp = PanelPlacement(x_mm=50, y_mm=50, width_mm=100, height_mm=100, rotation_deg=45)
    corners = panel_corners_wall(pp)
    # TL corner should now be straight above the centre.
    assert approx(corners[0], Point(100, 100 - 50 * math.sqrt(2)), 1e-9)


# ----- accuracy at scale ---------------------------------------------------

def test_2m_span_accuracy():
    # Diagonal hole on a large panel: round-trip-equivalent precision must be sub-millimetre.
    pp = PanelPlacement(x_mm=0, y_mm=0, width_mm=2000, height_mm=2000, rotation_deg=37.5)
    w = panel_local_to_wall(pp, Point(1234.5, 678.9))
    # Check the distance from the panel centre is preserved.
    dx, dy = 1234.5 - 1000, 678.9 - 1000
    expected_r = math.hypot(dx, dy)
    actual_r = math.hypot(w.x - 1000, w.y - 1000)
    assert abs(expected_r - actual_r) < 1e-6


# ----- tiling --------------------------------------------------------------

def test_tile_wall_a4_covers_wall():
    tiles = tile_wall(800, 1200, A4, margin_mm=10)
    # Page printable = 190 x 277 mm. 800/190=4.21 -> 5 cols. 1200/277=4.33 -> 5 rows.
    assert len({(t.col, t.row) for t in tiles}) == len(tiles)
    cols = max(t.col for t in tiles) + 1
    rows = max(t.row for t in tiles) + 1
    assert cols == 5
    assert rows == 5
    # The union of printable areas must cover the wall.
    max_x = max(t.x_mm + t.width_mm for t in tiles)
    max_y = max(t.y_mm + t.height_mm for t in tiles)
    assert max_x >= 800 - 1e-9
    assert max_y >= 1200 - 1e-9


def test_tile_letter():
    tiles = tile_wall(200, 200, LETTER, margin_mm=10)
    assert len(tiles) >= 1


# ----- clipping ------------------------------------------------------------

def test_clip_segment_fully_inside():
    res = clip_segment_to_rect(Point(2, 2), Point(8, 8), 0, 0, 10, 10)
    assert res is not None
    a, b = res
    assert approx(a, Point(2, 2)) and approx(b, Point(8, 8))


def test_clip_segment_partly_outside():
    res = clip_segment_to_rect(Point(-5, 5), Point(5, 5), 0, 0, 10, 10)
    assert res is not None
    a, b = res
    assert approx(a, Point(0, 5)) and approx(b, Point(5, 5))


def test_clip_segment_fully_outside():
    assert clip_segment_to_rect(Point(-5, -5), Point(-1, -1), 0, 0, 10, 10) is None


# ----- helpers -------------------------------------------------------------

def test_fallback_hole_is_top_centre():
    h = fallback_hole(400, 300)
    assert h.x == 200 and h.y == 50


def test_hole_in_tile():
    from app.services.geometry import Tile
    t = Tile(0, 0, 0, 0, 100, 100, 210, 297, 10)
    assert hole_in_tile(Point(50, 50), t)
    assert not hole_in_tile(Point(150, 50), t)
