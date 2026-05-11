#!/usr/bin/env bash
set -euo pipefail

python -m app.cli init-db
python -m app.cli seed

exec gunicorn -w 2 -b 0.0.0.0:8000 --access-logfile - "app:create_app()"
