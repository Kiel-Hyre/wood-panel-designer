# Architecture

## Coordinate system (mm everywhere)

There is exactly one unit of length in this system: **millimetres**. Pixels exist only inside the browser rendering layer; nothing is ever stored as pixels or as percentages.

There are three frames:

1. **Wall frame.** Origin at the top-left corner of the customer's wall. +x to the right, +y down.
2. **Panel-local frame.** Origin at the panel's top-left corner when the panel is unrotated. +x right, +y down. Hole positions in the catalog are stored in this frame.
3. **Page frame (per tile of the printed template).** Origin at the top-left of the printable area on a sheet of A4/Letter. Same units (mm), then converted to PDF points at the last moment via `pt = mm * 72 / 25.4`.

A panel placement is:

```
x_mm, y_mm           — panel top-left in wall coords (BEFORE rotation)
width_mm, height_mm  — catalog dimensions (do not deform)
rotation_deg         — clockwise rotation around the panel's CENTRE
```

The pivot for rotation is `(x_mm + width_mm/2, y_mm + height_mm/2)`.

### Mapping panel-local → wall

```
1. p = (x_mm + hx, y_mm + hy)             // translate
2. p' = rotateCW(p, centre, rotation_deg) // rotate around centre
```

`rotateCW` with screen-down +y:
```
(x', y') = (cx + cos t (x - cx) - sin t (y - cy),
            cy + sin t (x - cx) + cos t (y - cy))
```

The same math is implemented twice — once in `backend/app/services/geometry.py` (authoritative, unit-tested), and once in `frontend/src/lib/geometry.js` (for live editor display only; not used for any output the customer relies on).

## Status state machine

```
DRAFT  →  UPLOADED  →  ARRANGING  →  PROOFING  →  APPROVED  →  PRINTED  →  SHIPPED
                 ↘            ↘            ↘
                  (back)       (back)       Request Changes
```

- `DRAFT → UPLOADED`: first photo uploaded.
- `UPLOADED → ARRANGING`: customer drops their first photo onto the wall (or hits Submit for review).
- `ARRANGING → PROOFING`: operator clicks **Send proof**.
- `PROOFING → APPROVED`: customer clicks **Approve** on the proof.
- `PROOFING → ARRANGING`: customer clicks **Request changes**, or operator clicks **Back to arranging**.
- `APPROVED → PRINTED`: operator clicks **Mark printed**.
- `PRINTED → SHIPPED`: operator clicks **Mark shipped**.

Invalid transitions are rejected by `Job.can_transition_to`. The customer-visible editor is read-only in `PROOFING`, `APPROVED`, `PRINTED`, and `SHIPPED`. The operator can edit in any state except `APPROVED`/`PRINTED`/`SHIPPED`.

## Request flow: photo upload

1. **Browser → Backend** `POST /api/jobs/:id/photos/presign` with `{filename, content_type}`. Backend creates a `Photo` row with `uploaded=false`, asks MinIO for a presigned `PUT` URL, returns the URL plus the photo id.
2. **Browser → MinIO** `PUT <presigned-url>` with the file bytes and the matching `Content-Type` header. No bytes flow through the backend.
3. **Browser → Backend** `POST /api/jobs/:id/photos/:photo_id/complete`. Backend `HEAD`s the object to confirm it exists, records the byte count, and (best-effort) reads the image to record pixel dimensions. Marks `uploaded=true`. If the job is still `DRAFT`, it moves to `UPLOADED`.
4. To display thumbnails, the backend issues short-lived presigned `GET` URLs on the photos listing endpoint.

## Request flow: autosave

1. The editor calls `emit('update:panels', next)` whenever the layout changes (drag, rotate, resize, undo, redo).
2. `JobEditor.vue` debounces those updates by 400 ms and `PUT`s the full panel array to `/api/jobs/:id/layout`.
3. The backend deletes all existing panels for the job and re-inserts the new set in a single transaction. If the customer is the editor and there's a panel and the status is `UPLOADED`, the status advances to `ARRANGING`.

## Request flow: 1:1 template PDF

```
1. GET /api/jobs/:id/template.pdf   (auth: customer (own) or operator)
2. Server loads job + panels + each panel's canvas_size + holes.
3. For each panel:
   - placement = PanelPlacement(x_mm, y_mm, width_mm, height_mm, rotation_deg)
   - holes = the canvas size's hole rows (or fallback_hole if empty)
4. tiles = tile_wall(wall_w, wall_h, page=A4, margin=10mm)
5. For each tile:
   - draw a faint printable-area rectangle
   - draw inward-pointing crop marks at each printable-area corner
   - for each panel:
     - clip panel edges to the tile's wall-coord rectangle
     - draw the visible edges in black at the corresponding page coords
     - for each hole: transform to wall coords through panel_local_to_wall;
       if it lands inside the tile, draw a red ✕ at the page coords
   - on the FIRST tile only, draw the 100 mm × 100 mm calibration square
   - footer with PRINT AT 100% reminder
6. emit page
```

## Print master export

When a job is `APPROVED`:

```
GET /api/jobs/:id/print-master.zip   (operator only)
```

For each panel:
1. Compute target pixel dimensions: `mm * 300 / 25.4`.
2. Download the source photo bytes from object storage.
3. Cover-crop with Pillow to the panel's aspect ratio.
4. Save JPEG at 300 dpi (EXIF dpi tag set), quality 92.
5. Append to the zip with a filename like `panel-01_400x300.jpg`.

A `MANIFEST.txt` lists every panel filename + source photo filename + dimensions.

## Auth model

- Two roles: `customer`, `operator`. Stored on the `users.role` column.
- Customer routes use `current_user()` + `get_owned_job(job_id, user)` which 403s on cross-customer access.
- Operator routes use `@operator_required`. Operators can see and edit any job.
- JWT in `Authorization: Bearer <token>`. No refresh token. No expiry in dev — set `JWT_ACCESS_TOKEN_EXPIRES` for prod.
- Passwords stored as scrypt(password + salt). Salts are per-user, 16 bytes of urandom hex.

## Data model

```
users(id, email UNIQUE, password_salt, password_hash, role, created_at)
jobs(id, customer_id FK users, title, wall_width_mm, wall_height_mm, status, created_at, updated_at)
photos(id, job_id FK jobs, object_key, filename, content_type, width_px, height_px, bytes, uploaded, created_at)
canvas_sizes(id, name, width_mm, height_mm, thickness_mm, price_cents, active, created_at)
hole_positions(id, canvas_size_id FK canvas_sizes, label, x_mm, y_mm)
panels(id, job_id FK jobs, canvas_size_id FK canvas_sizes, photo_id FK photos NULL,
       x_mm, y_mm, rotation_deg, z, label, updated_at)
proofs(id, job_id FK jobs, sent_at, approved_at, changes_requested_at, notes)
```

All `_mm` columns are `FLOAT` (so editor positions can hold 0.5 mm, but the snap step is 10 mm by default).

## Why a full PUT of the layout instead of granular endpoints

The customer is editing a small graph (typically 1-20 panels). The pragmatic choice was to autosave the whole layout in one transaction:

- Conflict-free: the last client's write wins, no merge required.
- Easy to undo on the server: there is no server-side undo state.
- Easy to make atomic: the operation is `DELETE * WHERE job_id=… ; INSERT new`.

Tradeoff: not ideal for multi-user concurrent editing. The brief specifies single-customer-per-job and single-operator-touching-a-job-at-a-time, so this is fine.

## What I'd add next

- Email verification + password reset.
- Multi-tenant operator orgs.
- Server-side photo orientation normalisation.
- An actual S3 / R2 binding (the code uses `boto3`, so it's a config flip).
- Versioned proofs (currently we keep all proof rows; the UI only shows the latest).
- Localised paper presets (A3 + Tabloid) selectable from the operator's UI.
- A JS unit-test pass on `frontend/src/lib/geometry.js` paired with the Python tests.
