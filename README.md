# Panel Wall Designer

Web app for printing customer photos onto wood panels and arranging them on a wall. Customers upload photos, lay them out at scale, submit for review, and download a **1:1 hanging template** they tape to the wall and drill through.

The 1:1 template is the safety-critical output. See [docs/PRINTING.md](docs/PRINTING.md) for the printing/assembly procedure and the calibration check that the customer must perform before drilling.

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Vue 3 + Vite + Pinia + vue-router |
| Backend | Flask 3 + SQLAlchemy 2 + Flask-JWT-Extended |
| Database | PostgreSQL 16 |
| Object storage | S3-compatible (MinIO in dev, swap for AWS S3 in prod) |
| PDF generation | ReportLab — sized in millimetres, converted to points (`mm * 72 / 25.4`) |
| Image processing | Pillow |
| Containerization | Docker Compose |

---

## Run it (Docker, recommended)

```bash
docker compose up --build
```

When everything is up:

| Service | URL |
| --- | --- |
| Web app | http://localhost:5173 |
| Backend API | http://localhost:8000/api |
| MinIO console | http://localhost:9001 (login `minio` / `minio12345`) |
| Postgres | localhost:5432 (db/user/pass: `panels`) |

The backend automatically:
- creates DB tables,
- ensures the `panels` bucket exists,
- seeds a starter canvas-size catalog,
- and seeds an operator account: **`ops@example.com` / `opspass123`**.

Sign up as a customer at http://localhost:5173/signup. Sign in as the operator at http://localhost:5173/login.

### Local dev (without Docker)

Backend:
```bash
cd backend
pip install -r requirements.txt
# Postgres + MinIO need to be running. Easiest: `docker compose up db minio minio-init`
DATABASE_URL=postgresql+psycopg2://panels:panels@localhost:5432/panels \
S3_ENDPOINT_INTERNAL=http://localhost:9000 \
S3_ENDPOINT_PUBLIC=http://localhost:9000 \
python -m app.cli init-db && python -m app.cli seed
gunicorn -w 2 -b 0.0.0.0:8000 "app:create_app()"
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

---

## Run tests

```bash
cd backend
python -m pytest -q
```

The geometry + PDF suite (`tests/test_geometry.py`, `tests/test_geometry_pdf.py`) covers:

- the `(panel local mm) → (wall mm)` mapping for every cardinal rotation,
- rotation around an offset pivot,
- accuracy at 2 m span,
- A4 + Letter page tiling,
- Liang-Barsky line clipping against tile rectangles,
- PDF builder smoke tests.

**Do not modify `app/services/geometry.py` without rerunning and extending these tests.** Drilling holes in the wrong wall is not a recoverable failure.

---

## Project layout

```
.
├── docker-compose.yml
├── README.md
├── docs/
│   ├── ARCHITECTURE.md       # data model, request flow, status state machine
│   ├── PRINTING.md           # how to print + verify the 1:1 template (READ THIS)
│   └── API.md                # endpoint reference
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── entrypoint.sh
│   └── app/
│       ├── __init__.py       # Flask factory
│       ├── cli.py            # init-db / seed
│       ├── config.py
│       ├── extensions.py
│       ├── models/           # SQLAlchemy models (User, Job, Photo, CanvasSize, HolePosition, Panel, Proof)
│       ├── routes/           # auth, jobs, photos, layouts, catalog, proofs, exports, operator
│       └── services/
│           ├── geometry.py        # panel-local → wall mm, rotation, tile clipping
│           ├── pdf_template.py    # 1:1 template + scaled reference sheet
│           ├── print_master.py    # 300 dpi per-panel zip
│           └── s3.py              # presigned PUT/GET, head, get bytes
│   └── tests/
│       ├── test_geometry.py
│       └── test_geometry_pdf.py
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.js, App.vue, router.js, styles.css
        ├── lib/api.js                  # axios with JWT
        ├── lib/geometry.js             # mirror of backend geometry (for live editor only)
        ├── stores/auth.js
        ├── views/
        │   ├── Home.vue, Login.vue, Signup.vue
        │   ├── CustomerJobs.vue, JobEditor.vue
        │   ├── OperatorPipeline.vue, Catalog.vue
        └── components/
            ├── PhotoTray.vue           # drag-drop upload, presigned PUT
            ├── WallEditor.vue          # SVG editor: drag, rotate, snap, undo/redo, autosave
            └── HoleEditor.vue          # mm-ruler hole picker
```

---

## Hard requirements check

| Requirement | Where |
| --- | --- |
| All measurements in mm end-to-end | DB columns are `_mm` only; no pixel/percent storage. `frontend/src/lib/geometry.js` mirrors backend. |
| Browser uploads to object storage via presigned PUT | `POST /api/jobs/:id/photos/presign` → frontend `XMLHttpRequest PUT`. See `backend/app/services/s3.py` and `frontend/src/components/PhotoTray.vue`. |
| Geometry mapping has unit tests | `backend/tests/test_geometry.py` (21 tests). |
| Customer can only see own jobs | `_helpers.py::get_owned_job` rejects cross-customer access with 403. |
| Customer cannot reach operator pages | `router.beforeEach` blocks routes with `meta.operator`; backend uses `@operator_required`. |
| Sessions persist across browser restarts | JWT in `localStorage`, no exp. |
| Sign-out works | `auth.logout()` clears `localStorage` + state. |
| Status pipeline DRAFT→…→SHIPPED with invalid transitions rejected | `models/job.py::TRANSITIONS`; operator endpoints use `Job.can_transition_to`. |
| Editor read-only after proof sent; Request Changes re-opens | `routes/layouts.py::_ensure_editable`; frontend `JobEditor.isReadonly`. |
| Calibration square + print-100% footer on the 1:1 PDF | `services/pdf_template.py::_draw_calibration_square` and `_draw_footer`. |
| Hole positions stored in mm (not pixels, not percentages) | `models/canvas_size.py::HolePosition.x_mm / y_mm` (Float). |
| Fallback hole for sizes with none | `services/geometry.py::fallback_hole` = (w/2, 50). UI flags catalog rows with no holes (`needs hole config`). |
| Undo/Redo ≥ 20 steps | `WallEditor.vue::MAX_HISTORY = 20`. |
| 10 mm snap on move | `WallEditor.vue::SNAP_MM = 10`. |

---

## Physical print verification — NOT yet performed

The brief says: "Do not consider it shippable until you have personally printed the template, taped it up, and verified dimensions + drill positions on real paper at least once."

I cannot physically print from this environment. The code is built and unit-tested for dimensional correctness, and the PDF emits at exact mm sizes (A4 = 595.2756 pt × 841.8898 pt). What's been verified:

- `mm * 72 / 25.4` matches the ISO/PDF standard exactly (sanity-checked at runtime: `mm(100) = 283.4646 pt`).
- All 21 geometry tests pass, including a 2 m-span accuracy test (`abs(r_expected - r_actual) < 1e-6`).
- 1:1 PDF tiling math verified: 2000 mm wall on A4 with 10 mm margins ⇒ 11 cols × 2 rows = 22 tiles, which is the expected ceiling-division result.
- The PDF contains a 100 mm × 100 mm calibration square on page 1 specifically so that the operator can verify the print chain on real paper.

**Before shipping to a customer**, an operator must perform the acceptance check in [docs/PRINTING.md §7](docs/PRINTING.md). The calibration square is the gate.

## Assumptions & simplifications

- **Photo on rotated panel**: the photo is rendered inside the panel's local frame; the panel-and-photo are rotated together (SVG `transform` on the editor, `Image.crop+rotate` in the print master is not applied since panels are physical and printed straight — the wall layout's rotation is just how the customer hangs the panel).
- **Print master output is JPEG at 300 dpi** with EXIF dpi metadata set. Cover-cropped to the panel aspect ratio so customer photos always fill the canvas (no padding bars).
- **JWT has no expiry** in dev (`JWT_ACCESS_TOKEN_EXPIRES=False`). For production, set an expiry and add refresh tokens.
- **Storage is one bucket, public-read for downloads**. MinIO is configured for downloadable objects in the init container.
- **Email-based auth only**. No password reset, no MFA, no email verification.
- **Single operator role**, no fine-grained permissions.
- **No real payments** — the catalog `price_cents` is for reference only.
- **Customer cannot edit job dimensions after creation** in the UI (the API allows it).
- **No automatic image rotation from EXIF** — we honor what Pillow returns; users should fix orientation before upload if it matters.
- **The PDF page size is hardcoded to A4** for the 1:1 template. Letter and A3 are supported in the service and can be exposed via a query param.

---

## See also

- [docs/PRINTING.md](docs/PRINTING.md) — printing the template at 100%, calibration check, taping tiles, drilling.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — coordinate system, status state machine, request flow.
- [docs/API.md](docs/API.md) — endpoint reference.
