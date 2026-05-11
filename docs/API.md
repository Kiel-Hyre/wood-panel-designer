# API Reference

Base URL: `http://localhost:8000/api`

All authenticated endpoints expect `Authorization: Bearer <jwt>` in the request header. Tokens are returned by `/auth/login` and `/auth/signup`.

Errors return `{"error": "..."}` with an appropriate HTTP status.

## Auth

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| POST | `/auth/signup` | `{"email","password"}` | `{"token","user":{id,email,role}}` |
| POST | `/auth/login` | `{"email","password"}` | `{"token","user":...}` |
| GET  | `/auth/me` | — | `{"user":...}` |

## Jobs (customer or operator)

| Method | Path | Notes |
| --- | --- | --- |
| GET    | `/jobs` | Customer: own jobs. Operator: all. |
| POST   | `/jobs` | Customer only. `{"title","wall_width_mm","wall_height_mm"}`. |
| GET    | `/jobs/:id` | Owner or operator. |
| PATCH  | `/jobs/:id` | Update title / dimensions. |
| POST   | `/jobs/:id/submit` | Customer submits for review. |
| POST   | `/jobs/:id/approve` | Customer approves a proof (only from `PROOFING`). |
| POST   | `/jobs/:id/request-changes` | Customer rejects a proof (only from `PROOFING`). |

## Photos

| Method | Path | Notes |
| --- | --- | --- |
| GET    | `/jobs/:id/photos` | Lists photos with short-lived presigned GET URLs. |
| POST   | `/jobs/:id/photos/presign` | `{"filename","content_type"}` → `{"photo","url","method":"PUT","headers"}`. Browser then `PUT`s the file to `url`. |
| POST   | `/jobs/:id/photos/:photo_id/complete` | Confirm the upload landed. Records bytes + (if Pillow can read) px dims. Bumps job to `UPLOADED` if it was `DRAFT`. |
| DELETE | `/jobs/:id/photos/:photo_id` | Delete from the job. |

## Layout (autosave)

| Method | Path | Notes |
| --- | --- | --- |
| GET    | `/jobs/:id/layout` | Returns `{panels:[...], wall_width_mm, wall_height_mm, status}`. |
| PUT    | `/jobs/:id/layout` | `{"panels":[{canvas_size_id, photo_id?, x_mm, y_mm, rotation_deg, z, label?}, ...]}`. Replaces the whole layout in one transaction. Customer cannot call this in `PROOFING`/`APPROVED`/`PRINTED`/`SHIPPED`. |

## Catalog (operator)

| Method | Path | Notes |
| --- | --- | --- |
| GET    | `/catalog` | All sizes for operator; only active for customers. |
| POST   | `/catalog` | Operator. `{"name","width_mm","height_mm","thickness_mm","price_cents","active"}`. |
| PATCH  | `/catalog/:id` | Operator. Partial. |
| DELETE | `/catalog/:id` | Operator. Soft delete: sets `active=false`. |
| PUT    | `/catalog/:id/holes` | Operator. Replaces full hole set: `{"holes":[{"label","x_mm","y_mm"}, ...]}`. Each `x_mm`/`y_mm` must fall inside the panel. |

## Proofs

| Method | Path | Notes |
| --- | --- | --- |
| POST   | `/jobs/:id/proof/send` | Operator. Moves job from `ARRANGING`/`PROOFING` → `PROOFING`, creates a Proof row, locks the customer's editor. |
| GET    | `/jobs/:id/template.pdf` | Owner or operator. Streams the 1:1 hanging template. Default page A4. |
| GET    | `/jobs/:id/reference.pdf` | Owner or operator. Streams the scaled reference sheet. |

## Exports

| Method | Path | Notes |
| --- | --- | --- |
| GET    | `/jobs/:id/print-master.zip` | Operator. Only available once `APPROVED`+. Per-panel 300 dpi JPEGs + `MANIFEST.txt`. |

## Operator pipeline & status

| Method | Path | Notes |
| --- | --- | --- |
| GET    | `/operator/pipeline` | Operator. Returns `{pipeline:{STATUS:[job, ...], ...}}`. |
| POST   | `/operator/jobs/:id/mark-printed` | `APPROVED → PRINTED`. |
| POST   | `/operator/jobs/:id/mark-shipped` | `PRINTED → SHIPPED`. |
| POST   | `/operator/jobs/:id/back-to-arranging` | `PROOFING → ARRANGING`. |

## Health

| Method | Path |
| --- | --- |
| GET    | `/health` |
