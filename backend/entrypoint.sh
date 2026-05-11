#!/usr/bin/env bash
set -euo pipefail

mkdir -p ./data ./data/uploads

python -m app.cli init-db
python -m app.cli seed

exec uvicorn app:app --host 0.0.0.0 --port 8000
