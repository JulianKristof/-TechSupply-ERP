#!/usr/bin/env bash
# Detiene el servidor PostgreSQL propio del ERP.
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
pg_ctl -D "$RAIZ/basedatos" -m fast stop
