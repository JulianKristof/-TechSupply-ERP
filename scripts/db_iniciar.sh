#!/usr/bin/env bash
# Inicia el servidor PostgreSQL propio del ERP (independiente del PostgreSQL del sistema).
# La primera vez crea el clúster en ../basedatos, el usuario "techsupply" y las bases
# techsupply_erp (desarrollo) y techsupply_test (pruebas). Escucha solo en 127.0.0.1:5433.
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
DATOS="$RAIZ/basedatos"
PUERTO="${ERP_DB_PUERTO:-5433}"
ENV="$RAIZ/backend/.env"

if [ ! -f "$DATOS/PG_VERSION" ]; then
  echo "Creando el clúster de PostgreSQL en $DATOS ..."
  CLAVE="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
  ARCH_CLAVE="$(mktemp)"; printf '%s\n' "$CLAVE" > "$ARCH_CLAVE"
  initdb -D "$DATOS" -U techsupply --pwfile="$ARCH_CLAVE" --auth=scram-sha-256 -E UTF8 --locale=C.UTF-8 >/dev/null
  rm -f "$ARCH_CLAVE"
  cat >> "$DATOS/postgresql.conf" <<CONF
listen_addresses = '127.0.0.1'
port = $PUERTO
unix_socket_directories = '$DATOS'
CONF
  NUEVO=1
fi

if pg_ctl -D "$DATOS" status >/dev/null 2>&1; then
  echo "PostgreSQL del ERP ya está en ejecución (puerto $PUERTO)."
else
  pg_ctl -D "$DATOS" -l "$DATOS/servidor.log" -w start >/dev/null
  echo "PostgreSQL del ERP iniciado en 127.0.0.1:$PUERTO."
fi

if [ "${NUEVO:-0}" = 1 ]; then
  export PGPASSWORD="$CLAVE"
  psql -h 127.0.0.1 -p "$PUERTO" -U techsupply -d postgres -qc "CREATE DATABASE techsupply_erp"
  psql -h 127.0.0.1 -p "$PUERTO" -U techsupply -d postgres -qc "CREATE DATABASE techsupply_test"
  if [ ! -f "$ENV" ]; then
    sed -e "s#^DATABASE_URL=.*#DATABASE_URL=postgresql+psycopg://techsupply:$CLAVE@127.0.0.1:$PUERTO/techsupply_erp#" \
        -e "s#^SECRET_KEY=.*#SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')#" \
        "$RAIZ/backend/.env.example" > "$ENV"
    echo "TEST_DATABASE_URL=postgresql+psycopg://techsupply:$CLAVE@127.0.0.1:$PUERTO/techsupply_test" >> "$ENV"
    chmod 600 "$ENV"
    echo "Se creó backend/.env con la conexión (la contraseña solo está en ese archivo)."
  else
    echo "AVISO: backend/.env ya existía; actualice DATABASE_URL con la contraseña: $CLAVE"
  fi
fi
