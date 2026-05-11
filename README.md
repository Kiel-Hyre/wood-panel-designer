# Panel Wall Designer

Web app for printing customer photos onto wood panels and arranging them on a wall. Customers upload photos, lay them out at scale, submit for review, and download a **1:1 hanging template** they tape to the wall and drill through.

The 1:1 template is the safety-critical output. See [docs/PRINTING.md](docs/PRINTING.md) for the printing/assembly procedure and the calibration check that the customer must perform before drilling.

---

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Vue 3 + Vite + Pinia + vue-router (built and served by the backend) |
| Backend | FastAPI + SQLAlchemy 2 + PyJWT |
| Database | SQLite by default — flip `DATABASE_URL` to use Postgres |
| Object storage | Local disk by default — flip `STORAGE_BACKEND=s3` to use S3 / MinIO / R2 / GCS |
| PDF generation | ReportLab — sized in millimetres, converted to points (`mm * 72 / 25.4`) |
| Image processing | Pillow |
| Containerization | One image, multi-stage Docker build (node → python) |

The default dev setup runs everything in one container with no external dependencies — SQLite file + uploaded photos live in `./data/`. The same image runs unchanged in production once you point `DATABASE_URL` and `STORAGE_BACKEND` at managed services. See [Deploying to production](#deploying-to-production).

---

## Run it (Docker, recommended)

```bash
docker compose up --build
```

Open http://localhost:8000. The backend automatically:
- creates the SQLite DB and the `./data/uploads/` directory,
- runs lightweight schema migrations,
- seeds a starter canvas-size catalog,
- seeds an operator account: **`ops@example.com` / `opspass123`**.

Sign up as a customer at http://localhost:8000/signup. Sign in as the operator at http://localhost:8000/login.

### Local dev (without Docker)

Backend:
```bash
cd backend
pip install -r requirements.txt
python -m app.cli init-db && python -m app.cli seed
uvicorn app:app --reload --port 8000
```

Frontend (only if you want hot-reload — otherwise the backend serves the built bundle):
```bash
cd frontend
npm install
npm run dev      # http://localhost:5173, talks to backend on :8000
```

To produce the bundle the backend serves, run `npm run build` from `frontend/`; the output lands in `frontend/dist/`. Set `STATIC_ROOT` to that path when running the backend outside Docker.

---

## Configuration

All config is read from environment variables. Defaults are dev-friendly.

| Var | Default | Notes |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./data/app.db` | e.g. `postgresql+psycopg2://user:pass@host:5432/db` for prod |
| `JWT_SECRET` | `dev-change-me` | **must** be overridden in production |
| `STORAGE_BACKEND` | `local` | or `s3` (works with AWS S3, MinIO, Cloudflare R2, GCS interop) |
| `LOCAL_UPLOAD_ROOT` | `./data/uploads` | where local-mode files go |
| `S3_ENDPOINT_INTERNAL` | `http://localhost:9000` | server-to-storage URL (only used when `STORAGE_BACKEND=s3`) |
| `S3_ENDPOINT_PUBLIC` | `http://localhost:9000` | browser-to-storage URL — must be reachable from the customer's browser |
| `S3_BUCKET` / `S3_REGION` / `S3_ACCESS_KEY` / `S3_SECRET_KEY` | dev MinIO values | required when `STORAGE_BACKEND=s3` |
| `CORS_ORIGINS` | `http://localhost:8000,http://localhost:5173` | comma-separated allowlist |
| `STATIC_ROOT` | `./frontend_dist` | path to the built Vue bundle |
| `SEED_OPERATOR_EMAIL` / `SEED_OPERATOR_PASSWORD` | `ops@example.com` / `opspass123` | created on `cli seed` |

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
├── Dockerfile                     # multi-stage: node builds frontend → python image
├── docker-compose.yml             # one app service + ./data volume
├── README.md
├── docs/
│   ├── ARCHITECTURE.md            # data model, request flow, status state machine
│   ├── PRINTING.md                # how to print + verify the 1:1 template (READ THIS)
│   └── API.md                     # endpoint reference
├── backend/
│   ├── requirements.txt
│   ├── entrypoint.sh              # init-db + seed + uvicorn
│   └── app/
│       ├── __init__.py            # FastAPI app, lifespan, CORS, static-frontend mount
│       ├── cli.py                 # init-db / seed
│       ├── config.py              # env-driven settings (storage / db / cors / static root)
│       ├── db.py                  # SQLAlchemy 2 Base + engine + get_db dependency
│       ├── deps.py                # PyJWT auth, get_current_user, require_operator
│       ├── models/                # User, Job, Photo, CanvasSize, HolePosition, Panel, Proof
│       ├── routes/                # auth, jobs, photos, layouts, catalog, proofs, exports, operator, demo, uploads
│       └── services/
│           ├── geometry.py            # panel-local → wall mm, rotation, tile clipping
│           ├── pdf_template.py        # 1:1 template + scaled reference sheet
│           ├── print_master.py        # 300 dpi per-panel zip
│           ├── storage.py             # Storage protocol
│           ├── storage_local.py       # disk + HMAC-signed PUT/GET URLs
│           └── storage_s3.py          # real S3 presigned URLs (S3/MinIO/R2/GCS)
│   └── tests/
│       ├── test_geometry.py
│       └── test_geometry_pdf.py
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.js, App.vue, router.js, styles.css
        ├── lib/api.js                  # axios with JWT; defaults to same-origin
        ├── lib/geometry.js             # mirror of backend geometry (live editor only)
        ├── stores/auth.js
        ├── views/
        │   ├── Home.vue, Login.vue, Signup.vue
        │   ├── CustomerJobs.vue, JobEditor.vue
        │   ├── OperatorPipeline.vue, Catalog.vue
        └── components/
            ├── PhotoTray.vue           # drag-drop upload, signed PUT
            ├── WallEditor.vue          # SVG editor: drag, rotate, snap, undo/redo, autosave
            └── HoleEditor.vue          # mm-ruler hole picker
```

---

## Hard requirements check

| Requirement | Where |
| --- | --- |
| All measurements in mm end-to-end | DB columns are `_mm` only; no pixel/percent storage. `frontend/src/lib/geometry.js` mirrors backend. |
| Browser uploads to object storage via signed PUT | `POST /api/jobs/:id/photos/presign` returns a URL the browser PUTs to. Local mode signs `/api/uploads/<key>` with HMAC; S3 mode returns a real presigned URL. See `backend/app/services/storage_local.py`, `storage_s3.py`, and `frontend/src/components/PhotoTray.vue`. |
| Geometry mapping has unit tests | `backend/tests/test_geometry.py` (21 tests). |
| Customer can only see own jobs | `app/deps.py::get_owned_job` rejects cross-customer access with 403. |
| Customer cannot reach operator pages | `router.beforeEach` blocks routes with `meta.operator`; backend uses `Depends(require_operator)`. |
| Sessions persist across browser restarts | JWT in `localStorage`, no exp. |
| Sign-out works | `auth.logout()` clears `localStorage` + state. |
| Status pipeline DRAFT→…→SHIPPED with invalid transitions rejected | `models/job.py::TRANSITIONS`; operator endpoints use `Job.can_transition_to`. |
| Editor read-only after proof sent; Request Changes re-opens | `routes/layouts.py::_ensure_editable`; frontend `JobEditor.isReadonly`. |
| Calibration square + print-100% footer on the 1:1 PDF | `services/pdf_template.py::_draw_calibration_square` and `_draw_footer`. |
| Hole positions stored in mm (not pixels, not percentages) | `models/canvas_size.py::HolePosition.x_mm / y_mm` (Float). |
| Fallback hole for sizes with none | `services/geometry.py::fallback_hole` = (w/2, 50). UI flags catalog rows with no holes. |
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

- **Photo on rotated panel**: the photo is rendered inside the panel's local frame; the panel-and-photo are rotated together (SVG `transform` on the editor). The print master prints panels straight — wall-layout rotation is just how the customer hangs the panel.
- **Print master output is JPEG at 300 dpi** with EXIF dpi metadata set. Cover-cropped to the panel aspect ratio so customer photos always fill the canvas (no padding bars).
- **JWT has no expiry**. For production, set one and add refresh tokens.
- **Local storage**: signed `/api/uploads/<key>` URLs are HMAC'd with `JWT_SECRET` and expire after 1 h. Anyone with a live URL can read/write that key — the URL is the capability.
- **Email-based auth only**. No password reset, no MFA, no email verification.
- **Single operator role**, no fine-grained permissions.
- **No real payments** — the catalog `price_cents` is for reference only.
- **Customer cannot edit job dimensions after creation** in the UI (the API allows it).
- **No automatic image rotation from EXIF** — we honor what Pillow returns; users should fix orientation before upload if it matters.
- **The PDF page size is hardcoded to A4** for the 1:1 template. Letter and A3 are supported in the service and can be exposed via a query param.

---

## Deploying to production

The dev container is **only stateless if you swap SQLite + local storage for managed services**. Serverless container platforms (Cloud Run, Fargate) don't preserve disk between invocations, so for those you need both:

- **Database**: managed Postgres (Cloud SQL on GCP, RDS on AWS, Neon, Supabase, …).
- **Object storage**: an S3-compatible bucket (AWS S3, Cloudflare R2, MinIO, GCS interop).

The same Docker image runs everywhere — only environment variables change. The minimum production override:

```env
DATABASE_URL=postgresql+psycopg2://USER:PASS@HOST:5432/DB
JWT_SECRET=<32+ random bytes>
STORAGE_BACKEND=s3
S3_ENDPOINT_INTERNAL=https://s3.<region>.amazonaws.com
S3_ENDPOINT_PUBLIC=https://<bucket>.s3.<region>.amazonaws.com
S3_BUCKET=<bucket>
S3_REGION=<region>
S3_ACCESS_KEY=<key>
S3_SECRET_KEY=<secret>
CORS_ORIGINS=https://yourapp.example.com
STATIC_ROOT=./frontend_dist
```

### Option A — AWS (Fargate + RDS + S3)

| Piece | Service | Notes |
| --- | --- | --- |
| Compute | **ECS on Fargate** behind an ALB | one task definition, image pushed to ECR. Min 1 task always running — no scale-to-zero. |
| Database | **RDS Postgres** | smallest instance is `db.t4g.micro`. Same VPC as Fargate. |
| Storage | **S3 bucket** | bucket CORS must allow `PUT` from your app's origin (presigned PUTs come from the browser). |
| Secrets | **Secrets Manager** | inject `DATABASE_URL`, `JWT_SECRET`, `S3_*` into the task definition. |
| Frontend | Baked into the image (default), **or** push `frontend/dist/` to CloudFront + S3 and set `VITE_API_BASE` at build time. |
| DNS / TLS | **ACM cert + Route 53 + ALB** | terminate TLS at the ALB, forward 80→443→8000. |

Bucket CORS for the S3 bucket (one-time):
```json
[{
  "AllowedOrigins": ["https://yourapp.example.com"],
  "AllowedMethods": ["GET", "PUT"],
  "AllowedHeaders": ["*"],
  "MaxAgeSeconds": 3600
}]
```

Cost floor: ALB (~$16/mo) + Fargate 0.25 vCPU/0.5 GB (~$9/mo) + `db.t4g.micro` (~$13/mo) + S3 pennies ≈ **~$40/mo** minimum.

### Option B — Google Cloud (Cloud Run + Cloud SQL + GCS)

| Piece | Service | Notes |
| --- | --- | --- |
| Compute | **Cloud Run** | scales to zero — cheapest idle. Image pushed to Artifact Registry. Cold starts ~1–2s. |
| Database | **Cloud SQL Postgres** | connect via the Cloud SQL Auth Proxy (UNIX socket) **or** private IP. Smallest tier is db-f1-micro / e2-micro. |
| Storage | **Cloud Storage bucket** with **HMAC interoperability keys** | the existing `storage_s3.py` works against GCS unchanged — set `S3_ENDPOINT_INTERNAL=https://storage.googleapis.com`. |
| Secrets | **Secret Manager** | injected as env vars on the Cloud Run service. |
| Frontend | Baked into the image (default), **or** Firebase Hosting / Cloud Storage + Cloud CDN if you want it on a CDN. |
| DNS / TLS | Cloud Run domain mappings, certs auto-issued. |

GCS HMAC key creation: `gcloud storage hmac create <service-account>@<project>.iam.gserviceaccount.com`. Bucket CORS:
```json
[{
  "origin": ["https://yourapp.example.com"],
  "method": ["GET", "PUT"],
  "responseHeader": ["*"],
  "maxAgeSeconds": 3600
}]
```

Cost floor: Cloud Run scales to zero (only charges on requests; cents/day for low traffic) + Cloud SQL `e2-micro` (~$10/mo) + GCS pennies ≈ **~$10–15/mo** for low traffic.

**Caveat**: GCS's S3-compat API supports plain GET/PUT but is not 100% feature-identical with AWS S3. Presigned PUT/GET (what this app uses) works. If you ever need multipart uploads or bucket events, write a small `storage_gcs.py` using `google-cloud-storage`.

### Option C — Simpler / cheaper alternatives

If you don't need Fargate/Cloud Run specifically:

- **Render** (Web Service + managed Postgres + S3 or R2): closest to one-click. ~$7/mo backend + $7/mo Postgres + storage.
- **Railway** (single project, multiple services, integrated Postgres + volumes): closest to `docker-compose` semantics. Trial credit, then ~$5/service/mo.
- **Fly.io** (Fly Machines + Fly Postgres + Tigris S3): cheapest with persistent volumes; ~$5/mo backend if it stays small.
- **VPS + Docker** (Hetzner, DigitalOcean, …): cheapest of all (~$5–10/mo); you manage Postgres, TLS, backups yourself. Fine for a small operator-run service.

### Production checklist

- [ ] `JWT_SECRET` is 32+ random bytes from `secrets.token_urlsafe(32)`, stored in your secret manager.
- [ ] JWT expiry is set (currently `JWT_ACCESS_TOKEN_EXPIRES=False`-equivalent — token has no `exp`). Add an `exp` claim in `deps.create_token` and a refresh flow.
- [ ] `CORS_ORIGINS` is your real domain, not `*`.
- [ ] Bucket CORS allows `PUT` and `GET` only from your domain.
- [ ] Bucket lifecycle rule deletes orphaned `jobs/<id>/photos/*` after N days for jobs that never get submitted.
- [ ] Database backups enabled (RDS / Cloud SQL: automated).
- [ ] HTTPS only at the edge — the FastAPI container itself stays on plain HTTP behind the proxy.
- [ ] Run `uvicorn` with `--workers N` or behind `gunicorn -k uvicorn.workers.UvicornWorker` for concurrency under load.
- [ ] Verify the 1:1 print template on real paper in production — the calibration square is the gate (see [docs/PRINTING.md §7](docs/PRINTING.md)).

---

## See also

- [docs/PRINTING.md](docs/PRINTING.md) — printing the template at 100%, calibration check, taping tiles, drilling.
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — coordinate system, status state machine, request flow.
- [docs/API.md](docs/API.md) — endpoint reference.
