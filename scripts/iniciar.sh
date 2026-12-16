#!/usr/bin/env bash
# Arranca todo el ERP: base de datos propia, API (puerto 8000) e interfaz (puerto 5173).
# Ctrl+C detiene la API y la interfaz; la base sigue activa (scripts/db_detener.sh para apagarla).
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
"$RAIZ/scripts/db_iniciar.sh"

cd "$RAIZ/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
fi
if ! .venv/bin/python -c "import app.models, sqlalchemy as s; from app.database import engine; \
     exit(0 if s.inspect(engine).has_table('usuario') else 1)" 2>/dev/null; then
  echo "Creando el esquema y los datos de demostración..."
  .venv/bin/python -m app.init_db --demo
fi
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 &
API=$!
trap 'kill $API 2>/dev/null' EXIT

cd "$RAIZ/frontend"
[ -d node_modules ] || npm install --no-audit --no-fund
echo "Abra http://localhost:5173"
npx vite --port 5173
