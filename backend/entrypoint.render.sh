#!/usr/bin/env bash
set -euo pipefail

# On Render with a Disk mounted at /app/data this persists across deploys.
# Without a Disk this dir is ephemeral — every deploy starts with a fresh
# SQLite file. Fine for demos; not what you want in real production.
mkdir -p ./data ./data/uploads

python -m app.cli init-db
python -m app.cli seed

# Render injects PORT (typically 10000). Fall back to 8000 for local runs.
exec uvicorn app:app --host 0.0.0.0 --port "${PORT:-8000}"
