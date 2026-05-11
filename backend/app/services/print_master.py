"""Per-panel print master files at 300 dpi, packaged as a zip."""
from __future__ import annotations

import io
import zipfile
from PIL import Image

from . import s3


DPI = 300


def mm_to_px(mm: float, dpi: int = DPI) -> int:
    return int(round(mm * dpi / 25.4))


def _resize_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize ``img`` to cover (target_w, target_h), centre-cropped."""
    src_w, src_h = img.size
    if src_w == 0 or src_h == 0:
        return Image.new("RGB", (target_w, target_h), (255, 255, 255))
    src_ratio = src_w / src_h
    dst_ratio = target_w / target_h
    if src_ratio > dst_ratio:
        new_h = target_h
        new_w = int(round(src_ratio * new_h))
    else:
        new_w = target_w
        new_h = int(round(new_w / src_ratio))
    resized = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def build_print_master_zip(job, output: io.BytesIO) -> None:
    z = zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED)
    manifest_lines = [
        f"Job: {job.id}",
        f"Title: {job.title}",
        f"Wall: {job.wall_width_mm} x {job.wall_height_mm} mm",
        f"Panels: {len(job.panels)}",
        f"DPI: {DPI}",
        "",
    ]
    for i, panel in enumerate(sorted(job.panels, key=lambda p: (p.z or 0, p.id))):
        cs = panel.canvas_size
        if cs is None:
            continue
        w_px = mm_to_px(cs.width_mm)
        h_px = mm_to_px(cs.height_mm)
        if panel.photo and panel.photo.uploaded:
            data = s3.get_bytes(panel.photo.object_key)
            with Image.open(io.BytesIO(data)) as im:
                im = im.convert("RGB")
                cropped = _resize_cover(im, w_px, h_px)
                cropped.info["dpi"] = (DPI, DPI)
                buf = io.BytesIO()
                cropped.save(buf, format="JPEG", dpi=(DPI, DPI), quality=92)
                buf.seek(0)
                fname = f"panel-{i + 1:02d}_{cs.name.replace(' ', '_')}.jpg"
                z.writestr(fname, buf.read())
                manifest_lines.append(
                    f"{fname}  ->  {panel.photo.filename}  "
                    f"({cs.width_mm}x{cs.height_mm} mm, {w_px}x{h_px} px @ {DPI} dpi)"
                )
        else:
            # Placeholder white tile so the operator notices a missing photo.
            blank = Image.new("RGB", (w_px, h_px), (255, 255, 255))
            buf = io.BytesIO()
            blank.save(buf, format="JPEG", dpi=(DPI, DPI), quality=85)
            buf.seek(0)
            fname = f"panel-{i + 1:02d}_{cs.name.replace(' ', '_')}_NO_PHOTO.jpg"
            z.writestr(fname, buf.read())
            manifest_lines.append(f"{fname}  ->  (no photo assigned)")
    z.writestr("MANIFEST.txt", "\n".join(manifest_lines))
    z.close()
