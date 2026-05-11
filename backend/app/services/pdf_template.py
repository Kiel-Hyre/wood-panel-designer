"""Generate the 1:1 tiled hanging template PDF and a scaled reference sheet.

DIMENSIONAL CORRECTNESS IS THE WHOLE POINT OF THIS FILE.

Rules
-----
1. PDF page size is set explicitly in MILLIMETRES converted to POINTS via
   ``mm_to_pt = lambda mm: mm * 72.0 / 25.4``. Do NOT use reportlab's
   ``A4`` symbol; print drivers handle ISO/Letter at exact mm and the user
   needs us to be exact.
2. Everything we draw on a page is expressed in mm, converted to points at
   the last possible moment.
3. The PDF MUST be printed at "Actual size" / 100%. The template itself
   includes a 100 mm x 100 mm calibration square that the customer measures
   with a ruler before taping anything up. The footer of every page repeats
   the print-100% instruction.
4. Hole positions are stored in mm relative to panel top-left. We transform
   them through the panel's rotation (panel.services.geometry) before
   plotting on the wall, then offset by tile origin to get page coords.
"""
from __future__ import annotations

import io
from typing import Iterable, Sequence

from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.colors import black, red, white, HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from .geometry import (
    A4,
    A3,
    LETTER,
    PageSizeMM,
    PanelPlacement,
    Point,
    Tile,
    fallback_hole,
    hole_in_tile,
    panel_corners_wall,
    panel_edges_clipped_to_tile,
    panel_local_to_wall,
    tile_wall,
)


MM_PER_INCH = 25.4
PT_PER_INCH = 72.0
PT_PER_MM = PT_PER_INCH / MM_PER_INCH


def mm(v: float) -> float:
    return v * PT_PER_MM


# ---------------------------------------------------------------------------
# Common helpers
# ---------------------------------------------------------------------------

def _draw_footer(c: rl_canvas.Canvas, page_mm: PageSizeMM, line: str):
    c.setFont("Helvetica", 8)
    c.setFillColor(black)
    c.drawCentredString(mm(page_mm.width_mm / 2), mm(5.0), line)


def _draw_crop_marks(c: rl_canvas.Canvas, page_mm: PageSizeMM, margin_mm: float):
    """Crop marks at the four printable-area corners.

    Each mark is two strokes (one horizontal, one vertical) that point inwards,
    so taped neighbours align mark-to-mark. Length 6 mm, weight 0.25 pt.
    """
    L = 6.0
    c.setStrokeColor(black)
    c.setLineWidth(0.25)
    corners = [
        (margin_mm, margin_mm),
        (page_mm.width_mm - margin_mm, margin_mm),
        (margin_mm, page_mm.height_mm - margin_mm),
        (page_mm.width_mm - margin_mm, page_mm.height_mm - margin_mm),
    ]
    for x_mm, y_mm in corners:
        # cross style: arm goes inward (toward page centre)
        ix = 1 if x_mm < page_mm.width_mm / 2 else -1
        iy = 1 if y_mm < page_mm.height_mm / 2 else -1
        c.line(mm(x_mm), mm(y_mm), mm(x_mm + ix * L), mm(y_mm))
        c.line(mm(x_mm), mm(y_mm), mm(x_mm), mm(y_mm + iy * L))


def _draw_calibration_square(c: rl_canvas.Canvas, page_mm: PageSizeMM):
    """100 mm x 100 mm reference square in the upper-left printable area.

    Drawn only on the FIRST page. Labelled with text so the customer can
    measure with a ruler before printing the rest.
    """
    side = 100.0
    # Place at (margin + 5, margin + 5) so it isn't right against the crop marks.
    pad = 15.0
    x0 = pad
    y0 = page_mm.height_mm - pad - side  # bottom-left of square
    c.setStrokeColor(black)
    c.setLineWidth(1.5)
    c.rect(mm(x0), mm(y0), mm(side), mm(side), stroke=1, fill=0)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(mm(x0 + 3), mm(y0 + side - 6), "CALIBRATION SQUARE")
    c.setFont("Helvetica", 9)
    c.drawString(mm(x0 + 3), mm(y0 + side - 16),
                 "Measure this square with a ruler before taping anything up.")
    c.drawString(mm(x0 + 3), mm(y0 + side - 25),
                 "It must be 100.0 mm on each side (±1 mm).")
    c.drawString(mm(x0 + 3), mm(y0 + 4), "If smaller: your printer scaled to fit. Reprint at 100%.")
    # tick marks every 10 mm along the bottom edge
    c.setLineWidth(0.4)
    for i in range(0, 11):
        x = x0 + i * 10
        h = 3 if i % 5 else 5
        c.line(mm(x), mm(y0), mm(x), mm(y0 - h))


def _resolve_hole_locals(panel_holes: Sequence[tuple[str, float, float]],
                        width_mm: float, height_mm: float) -> list[tuple[str, Point]]:
    """Return (label, local point) list, falling back to one centred hole."""
    if not panel_holes:
        h = fallback_hole(width_mm, height_mm)
        return [("centre (auto)", h)]
    return [(label, Point(x, y)) for label, x, y in panel_holes]


# ---------------------------------------------------------------------------
# Build tiled 1:1 template
# ---------------------------------------------------------------------------

def _gather_panel_data(job):
    """Return list of (placement, label, [(hole_label, hole_local_point), ...])."""
    out = []
    for i, panel in enumerate(sorted(job.panels, key=lambda p: (p.z or 0, p.id))):
        cs = panel.canvas_size
        if cs is None:
            continue
        placement = PanelPlacement(
            x_mm=panel.x_mm,
            y_mm=panel.y_mm,
            width_mm=float(cs.width_mm),
            height_mm=float(cs.height_mm),
            rotation_deg=panel.rotation_deg or 0.0,
        )
        holes_raw = [(h.label or "hole", h.x_mm, h.y_mm) for h in cs.holes]
        holes = _resolve_hole_locals(holes_raw, cs.width_mm, cs.height_mm)
        label = panel.label or f"P{i + 1}"
        out.append((placement, label, holes, cs.name))
    return out


def _tile_has_content(tile: Tile, panels) -> bool:
    """A tile has content if any panel edge crosses it or any drill mark lands in it."""
    for placement, _label, holes, _cs_name in panels:
        if panel_edges_clipped_to_tile(placement, tile):
            return True
        for _h_label, local in holes:
            if hole_in_tile(panel_local_to_wall(placement, local), tile):
                return True
    return False


def _draw_assembly_map(c: rl_canvas.Canvas, page: PageSizeMM, tiles, content_flags,
                       wall_w_mm, wall_h_mm, included_tile_indexes):
    """Small overview on page 1 showing the full wall grid and which tiles are included."""
    cols = max(t.col for t in tiles) + 1
    rows = max(t.row for t in tiles) + 1
    pad = 15.0
    side_w = page.width_mm - 2 * pad
    map_x = pad
    map_y = pad + 70  # above the bottom, below the calibration square
    # Place the map in the centre-right of page 1.
    box_w = 80.0
    box_h = box_w * (wall_h_mm / wall_w_mm) if wall_w_mm > 0 else box_w
    if box_h > 100:
        box_h = 100
        box_w = box_h * (wall_w_mm / wall_h_mm)
    bx = page.width_mm - pad - box_w
    by = page.height_mm - pad - box_h - 15
    c.setFont("Helvetica-Bold", 10)
    c.drawString(mm(bx), mm(by + box_h + 4), "ASSEMBLY MAP")
    c.setFont("Helvetica", 7)
    c.drawString(mm(bx), mm(by - 5), f"{len(included_tile_indexes)}/{len(tiles)} pages printed")
    c.drawString(mm(bx), mm(by - 10), f"Wall: {wall_w_mm:.0f} x {wall_h_mm:.0f} mm")
    c.setStrokeColor(black)
    c.setLineWidth(0.5)
    c.rect(mm(bx), mm(by), mm(box_w), mm(box_h), stroke=1, fill=0)
    cell_w = box_w / cols
    cell_h = box_h / rows
    for i, t in enumerate(tiles):
        cx = bx + t.col * cell_w
        cy = by + box_h - (t.row + 1) * cell_h
        if i in included_tile_indexes:
            c.setFillColor(HexColor("#cfe2f3"))
            c.rect(mm(cx), mm(cy), mm(cell_w), mm(cell_h), stroke=1, fill=1)
            c.setFillColor(black)
        else:
            c.setStrokeColor(HexColor("#dddddd"))
            c.rect(mm(cx), mm(cy), mm(cell_w), mm(cell_h), stroke=1, fill=0)
            c.setStrokeColor(black)


def build_tiled_template_pdf(job, output: io.BytesIO,
                             page: PageSizeMM = A4,
                             margin_mm: float = 10.0,
                             skip_empty: bool = False) -> None:
    """Write a tiled 1:1 PDF to ``output``.

    The PDF prints at 100% scale. Each tile is the size of a real A4/Letter
    page; the printable area inside the margins is the slice of the wall
    drawn on that page. Crop marks at each printable-area corner let the
    customer butt tiles together. A calibration square appears on page 1.

    If ``skip_empty`` is True, tiles with no panel outlines and no drill
    marks are omitted (except page 1, which always carries the calibration
    square). When skipping, each printed tile carries its wall-coord origin
    in the footer so the customer can position it with a tape measure.
    """
    panels = _gather_panel_data(job)
    tiles = tile_wall(job.wall_width_mm, job.wall_height_mm, page, margin_mm=margin_mm)
    content_flags = [_tile_has_content(t, panels) for t in tiles]
    if skip_empty:
        included = {i for i, has in enumerate(content_flags) if has}
        included.add(0)  # always include page 1 for the calibration square + map
    else:
        included = set(range(len(tiles)))

    c = rl_canvas.Canvas(output, pagesize=(mm(page.width_mm), mm(page.height_mm)))
    c.setTitle(f"Wall template - job {job.id}")
    c.setAuthor("Panel Wall Designer")
    c.setSubject("1:1 hanging template - print at 100% / Actual size")

    cols = max(t.col for t in tiles) + 1
    rows = max(t.row for t in tiles) + 1

    for idx, tile in enumerate(tiles):
        if idx not in included:
            continue
        # Mark the printable-area rectangle in a very light box so customers
        # can find it after cutting. Width 0.1pt.
        c.setStrokeColor(HexColor("#bbbbbb"))
        c.setLineWidth(0.1)
        c.rect(mm(tile.margin_mm), mm(tile.margin_mm),
               mm(tile.width_mm), mm(tile.height_mm), stroke=1, fill=0)

        _draw_crop_marks(c, page, margin_mm)

        # Tile content: panel outlines + hole crosses for this tile's wall area.
        for placement, label, holes, _cs_name in panels:
            edges = panel_edges_clipped_to_tile(placement, tile)
            if edges:
                c.setStrokeColor(black)
                c.setLineWidth(0.6)
                for a, b in edges:
                    c.line(
                        mm(tile.margin_mm + (a.x - tile.x_mm)),
                        mm(page.height_mm - tile.margin_mm - (a.y - tile.y_mm)),
                        mm(tile.margin_mm + (b.x - tile.x_mm)),
                        mm(page.height_mm - tile.margin_mm - (b.y - tile.y_mm)),
                    )
            # Label near the panel's top-left CORNER if visible in this tile.
            corners = panel_corners_wall(placement)
            tl = corners[0]
            if hole_in_tile(tl, tile):
                c.setFont("Helvetica", 7)
                c.setFillColor(HexColor("#333333"))
                tx = tile.margin_mm + (tl.x - tile.x_mm) + 2
                ty = page.height_mm - tile.margin_mm - (tl.y - tile.y_mm) - 5
                c.drawString(mm(tx), mm(ty), label)

            # Hole crosses
            for hole_label, local in holes:
                wall_pt = panel_local_to_wall(placement, local)
                if not hole_in_tile(wall_pt, tile):
                    continue
                page_x = tile.margin_mm + (wall_pt.x - tile.x_mm)
                page_y = page.height_mm - tile.margin_mm - (wall_pt.y - tile.y_mm)
                _draw_hole_cross(c, page_x, page_y, hole_label)

        # Calibration square + assembly map on page 1.
        if idx == 0:
            _draw_calibration_square(c, page)
            _draw_assembly_map(
                c, page, tiles, content_flags,
                job.wall_width_mm, job.wall_height_mm, included,
            )

        # Footer + tile label (includes wall-coord origin so a tile can be positioned alone)
        _draw_footer(
            c, page,
            f"Job {job.id}  -  Tile (row {tile.row + 1}/{rows}, col {tile.col + 1}/{cols})"
            f"  -  starts at wall ({tile.x_mm:.0f}, {tile.y_mm:.0f}) mm"
            f"  -  PRINT AT 100% / ACTUAL SIZE.  DO NOT use 'Fit to page' or 'Shrink to printable area'."
        )
        c.showPage()
    c.save()


def _draw_hole_cross(c: rl_canvas.Canvas, x_mm: float, y_mm: float, label: str):
    """Draw a 14 mm × cross centred at (x_mm, y_mm) on the current page.

    Stroke colour is red so it contrasts with the black panel outlines.
    The exact crossing point is the drill mark.
    """
    arm = 7.0  # mm
    c.setStrokeColor(red)
    c.setLineWidth(0.8)
    c.line(mm(x_mm - arm), mm(y_mm - arm), mm(x_mm + arm), mm(y_mm + arm))
    c.line(mm(x_mm - arm), mm(y_mm + arm), mm(x_mm + arm), mm(y_mm - arm))
    # Tiny white-filled black-bordered dot at the exact crossing for precision.
    c.setFillColor(white)
    c.setStrokeColor(black)
    c.setLineWidth(0.3)
    c.circle(mm(x_mm), mm(y_mm), mm(0.8), stroke=1, fill=1)
    # Label
    c.setFillColor(red)
    c.setFont("Helvetica", 6)
    c.drawString(mm(x_mm + arm + 1), mm(y_mm + 1), label)
    c.setFillColor(black)


# ---------------------------------------------------------------------------
# Build scaled reference sheet
# ---------------------------------------------------------------------------

def build_reference_sheet_pdf(job, output: io.BytesIO, page: PageSizeMM = A4) -> None:
    panels = _gather_panel_data(job)
    c = rl_canvas.Canvas(output, pagesize=(mm(page.width_mm), mm(page.height_mm)))
    c.setTitle(f"Reference sheet - job {job.id}")

    margin = 12.0
    # Plan area
    plan_w = page.width_mm - 2 * margin
    plan_h = page.height_mm * 0.5
    scale = min(plan_w / job.wall_width_mm, plan_h / job.wall_height_mm)

    # Title
    c.setFont("Helvetica-Bold", 14)
    c.drawString(mm(margin), mm(page.height_mm - margin),
                 f"Reference Sheet - Job {job.id} - {job.title}")
    c.setFont("Helvetica", 9)
    c.drawString(mm(margin), mm(page.height_mm - margin - 6),
                 f"Wall: {job.wall_width_mm} mm wide x {job.wall_height_mm} mm tall.  "
                 f"Scale: 1 mm wall = {scale:.4f} mm paper.")

    # Plan rectangle: wall in scaled coords, top edge at (margin, page_h - margin - 12)
    wall_origin_x = margin
    wall_top_y_mm = page.height_mm - margin - 14
    wall_origin_y = wall_top_y_mm - job.wall_height_mm * scale
    c.setStrokeColor(black)
    c.setLineWidth(0.8)
    c.rect(mm(wall_origin_x), mm(wall_origin_y),
           mm(job.wall_width_mm * scale), mm(job.wall_height_mm * scale),
           stroke=1, fill=0)

    # Draw each panel scaled.
    for placement, label, holes, cs_name in panels:
        corners = panel_corners_wall(placement)
        pts = []
        for p in corners:
            px = wall_origin_x + p.x * scale
            py = wall_top_y_mm - p.y * scale
            pts.append((px, py))
        c.setStrokeColor(HexColor("#1f4e8a"))
        c.setLineWidth(0.6)
        path = c.beginPath()
        path.moveTo(mm(pts[0][0]), mm(pts[0][1]))
        for x, y in pts[1:]:
            path.lineTo(mm(x), mm(y))
        path.close()
        c.drawPath(path, stroke=1, fill=0)
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(HexColor("#1f4e8a"))
        c.drawCentredString(mm(cx), mm(cy - 1), label)
        c.setFillColor(black)

        for h_label, local in holes:
            wall_pt = panel_local_to_wall(placement, local)
            hx = wall_origin_x + wall_pt.x * scale
            hy = wall_top_y_mm - wall_pt.y * scale
            c.setFillColor(red)
            c.circle(mm(hx), mm(hy), mm(0.6), stroke=0, fill=1)
            c.setFillColor(black)

    # Table at the bottom.
    table_top_y = wall_origin_y - 6
    c.setFont("Helvetica-Bold", 9)
    c.drawString(mm(margin), mm(table_top_y),
                 "Panels and drill points (mm, wall origin = top-left)")
    c.setFont("Helvetica", 7.5)
    headers = ["Panel", "Size", "X mm", "Y mm", "W mm", "H mm", "Rot deg", "Drill points (wall mm)"]
    col_widths = [14, 28, 14, 14, 14, 14, 16, 70]
    row_y = table_top_y - 6
    x = margin
    for i, h in enumerate(headers):
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(mm(x), mm(row_y), h)
        x += col_widths[i]
    row_y -= 4
    c.setFont("Helvetica", 7.5)
    for placement, label, holes, cs_name in panels:
        if row_y < margin + 4:
            c.showPage()
            row_y = page.height_mm - margin
        x = margin
        drill_descs = []
        for h_label, local in holes:
            wp = panel_local_to_wall(placement, local)
            drill_descs.append(f"{h_label}: ({wp.x:.1f}, {wp.y:.1f})")
        cells = [
            label,
            cs_name,
            f"{placement.x_mm:.1f}",
            f"{placement.y_mm:.1f}",
            f"{placement.width_mm:.0f}",
            f"{placement.height_mm:.0f}",
            f"{placement.rotation_deg:.1f}",
            "; ".join(drill_descs),
        ]
        for i, val in enumerate(cells):
            c.drawString(mm(x), mm(row_y), val[:140])
            x += col_widths[i]
        row_y -= 4

    c.setFont("Helvetica-Oblique", 7)
    c.drawString(mm(margin), mm(5),
                 "This sheet is a scaled overview. Drill using the 1:1 template, "
                 "not this sheet.")
    c.save()
