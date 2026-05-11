# Printing & Assembly Guide — Wood Panel Wall Designer

## You will see THREE downloadable PDFs

| File | What it is | When to use |
| --- | --- | --- |
| `template-1to1.pdf` (full) | Every tile in the wall grid at actual size, including blank ones. Tape ALL pages together to form one giant template covering the whole wall. | Drilling. Use this if your wall is densely packed or you want a single taped-up template. |
| `template-1to1-compact.pdf` | Only the tiles that actually contain drill marks or panel outlines. Each tile shows its wall-coordinate origin in the footer (`starts at wall (x, y) mm`). | Drilling sparse layouts. Position each "island" of pages on the wall by measuring from the wall's top-left corner with a tape measure. |
| `reference.pdf` | Single page. A scaled bird's-eye view of the layout plus a table of every drill point in mm. | Quick overview, customer-facing proof, double-checking positions. **Do not drill from this — it is not actual size.** |

If you have a small panel on a large wall, the full template can be 50+ mostly-blank pages. The compact template skips the blanks and gives you the wall-coord position of each remaining tile, so you can position them independently with a tape measure. Use whichever workflow is easier for your wall.

---



**Treat this document as a safety-critical instruction sheet.** The 1:1 hanging template only works if it is printed at exactly 100% of its specified size and the tiles are aligned correctly. If the print is wrong, every drilled hole will be in the wrong place.

> If at any point your **calibration square** (printed on page 1) does not measure exactly 100 mm × 100 mm (±1 mm) with a ruler, **stop and reprint at 100% / Actual size**. Do not tape or drill until that square is correct.

---

## 1. Print at 100% / Actual size

The PDF page size is set in millimetres in the file. To preserve those millimetres, your print dialog must NOT scale the PDF. Here are the exact settings for the most common print stacks.

### Adobe Acrobat / Adobe Reader

1. File → Print.
2. Under **Page Sizing & Handling**, select **Actual size**. Do NOT select "Fit", "Shrink oversized pages", or "Choose paper source by PDF page size" if it would scale.
3. Confirm **Auto-Rotate and Center** is unchecked or your tiles will not stitch correctly.
4. Choose your paper size to match the template (A4 by default).
5. Print page 1 only as a calibration test.

### Google Chrome / Microsoft Edge

1. Ctrl + P.
2. Click **More settings**.
3. **Scale**: choose **Default** (Chrome) or **Actual size** (Edge). If you see a percentage field, set it to **100**. Do NOT use **Fit to printable area** or **Fit to page**.
4. **Paper size**: match the template (A4 by default).
5. **Margins**: choose **Default** (the template includes its own margins) or **None** if your printer requires it.
6. Print page 1 only as a calibration test.

### macOS Preview

1. File → Print.
2. Click **Show Details** if you only see the basic dialog.
3. **Paper Size**: A4.
4. **Orientation**: portrait.
5. Under **Scale**, choose **100%** (not "Scale to Fit").
6. Print page 1 only as a calibration test.

### Windows print dialog (Photos, Edge, generic)

1. Ctrl + P.
2. **Fit picture to frame** → **OFF** if shown.
3. **Margins**: Default.
4. **Quality**: best available; the template is line art.
5. Look for a **Scale**, **Sizing**, or **Page scaling** setting and set it to **100%** / **Actual size** / **None**.
6. Print page 1 only as a calibration test.

### Linux (CUPS / GTK print dialog)

1. Print dialog → **Page Setup** tab.
2. **Page Scaling** → **None** (or **No scaling**).
3. **Two-sided**: off.
4. Print page 1 only as a calibration test.

---

## 2. Calibration check — DO THIS BEFORE TAPING ANYTHING

Page 1 of the 1:1 template contains a **calibration square** labelled `CALIBRATION SQUARE`. It is supposed to be 100.0 mm × 100.0 mm.

Take a metal or wooden ruler that you trust. Measure each side of the printed square.

| Measurement | Action |
| --- | --- |
| 99–101 mm on every side | Great — your printer is honouring 100% scale. Continue. |
| Less than 99 mm | Your printer is shrinking the page. **Go back to your print dialog and re-select 100% / Actual size**. Common culprits: "Fit to printable area", an embedded "Auto-rotate and center" option, or a printer driver default. |
| Greater than 101 mm | Same fix — disable any "scale to fit" option. |
| Square is not square | Likely a printer paper-feed problem. Try another printer; if you must use this one, accept that the template will be slightly off and verify each panel's edges by tape measure after assembly. |

Do **not** proceed until your calibration square measures 100 mm ± 1 mm.

---

## 3. Print all pages and lay them out

Once calibration is good, print the entire PDF using the same settings.

Each page has:
- **Faint grey border** marking the printable area on that page.
- **Black tick marks** at each of the four printable-area corners — these are the crop marks.
- **Black panel outlines** where any panel falls on that page.
- **Red ✕ crosses** marking drill points. A small white-and-black dot at the exact crossing point is the actual drill mark.
- **Footer**: tile number (row/col) and the PRINT AT 100% reminder.

Lay all pages out on a large flat surface (floor or table) in the same grid arrangement they will be on the wall. Pages are numbered (row, col) in the footer.

---

## 4. Tape the tiles together

You have two options, both produce the same result:

### Option A — overlap and trim (recommended)

1. For each pair of horizontally adjacent pages, cut along the **right edge of the left page** at the crop marks (just inside the faint grey border).
2. Slide the right page underneath the left page until the inner edges of the **crop marks at the corners line up exactly**. The two crop marks (the inward-pointing arms) should overlap to form an "X".
3. Tape across the seam with low-tack masking tape on the back of the join.
4. Repeat vertically. Trim the bottom edge of the top page, slide the bottom page underneath, align the crop marks, tape on the back.

### Option B — butt and tape over

1. Don't trim anything. Place pages side by side so the **printable-area corners** (where the crop marks meet) touch.
2. Tape across the seam on the front with low-tack masking tape (will peel off cleanly later).
3. This is faster but can shift more easily. Re-check the calibration square once you've taped everything together.

After taping, **measure the calibration square again with your ruler**. If it has changed by more than 1 mm, you have shifted the alignment — peel and redo the affected seams.

---

## 5. Position the template on the wall

1. **Pick a reference edge.** Usually the side wall or door frame closest to the planned layout. Measure the distance from that edge to the left edge of the wall in the template (the printable area of the leftmost tile). Mark a vertical pencil line on the wall at that distance.
2. **Pick a reference height.** Usually the floor or the ceiling. Measure the distance from your reference to the top edge of the wall in the template. Mark a horizontal pencil line on the wall at that height.
3. **Check level.** Hold a spirit level along your horizontal pencil line. If it's off, re-mark.
4. **Tape the template to the wall.** Top-left corner of the template at the intersection of your two pencil lines. Tape the four corners first with painter's tape, then add tape every ~300 mm along the top edge. The bottom and side edges can hang free.
5. **Sanity check:** measure the calibration square one more time. Then measure the diagonal of a known panel rectangle on the template and compare to the spec (the reference PDF has every panel's dimensions printed in the table).

---

## 6. Drill

1. Use a **brad-point** or **centre punch** at each red ✕ to mark the wall through the paper. Press firmly; the mark goes through the paper into your wall surface.
2. Pull the template off the wall. The pencil/punch marks remain.
3. Drill at each marked point with the bit size your wall fixings require. Drill straight in, not at an angle.
4. Hang the panels. The catalog hole positions are configured per canvas size; a single panel with two D-rings will have two ✕'s and matching wall plugs.

If you prefer to drill **through** the paper without marking first: the paper will rip slightly around the bit but the cross still marks the centre. Peel the template away after all holes are drilled.

---

## 7. Acceptance criteria (operator)

Before we ship a template to a customer:

- [ ] The 1:1 PDF prints at A4. (Letter is supported via API; default is A4.)
- [ ] Page 1 contains a 100 mm × 100 mm calibration square, measured with a ruler on the actual printed page.
- [ ] The full template across **2 m** of taped pages is dimensionally correct to **±2 mm**. Measure with a tape measure on the assembled paper.
- [ ] Every red ✕ corresponds to a configured hole position for its panel's canvas size, transformed by the panel's rotation. Pick three panels and verify each ✕ position by measuring from the panel's printed top-left corner on the paper.
- [ ] Crop marks at every page corner are sharp and dark.
- [ ] The footer of every page says "PRINT AT 100% / ACTUAL SIZE".

You **must** print and tape a sample template end-to-end before approving the codebase as shippable. The geometry is unit-tested but only a tape measure on real paper confirms the printer chain is honest.
