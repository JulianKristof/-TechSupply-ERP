# ERP TechSupply Solutions — prototipo (Fase 3)

Implementación del diseño descrito en `../TechSupply_Fases1-3_Diseno_e_Implementacion_v4.docx`
(sección 10). Stack: **FastAPI + SQLAlchemy + PostgreSQL** (backend) y **React + Vite** (frontend).

```
techsupply_erp/
├── backend/
│   ├── app/
│   │   ├── shared/        # 7 componentes reutilizables: auth, search, reporting, audit,
│   │   │                  # notifications, validation, crud
│   │   ├── modules/       # inventario, compras, ventas, contabilidad, rrhh, reportes, seguridad
│   │   ├── config.py      # configuración por variables de entorno (.env)
│   │   ├── init_db.py     # esquema, roles, permisos, catálogo de cuentas y datos de demostración
│   │   ├── worker.py      # cola en segundo plano (correos/SMS, reportes programados, avisos)
│   │   └── main.py        # API REST
│   └── tests/             # 48 pruebas (pytest) contra PostgreSQL
└── frontend/              # interfaz React
```

## Requisitos

- Python 3.11 o superior
- PostgreSQL 14 o superior (solo los programas `initdb`, `pg_ctl` y `psql`; no hace falta configurar un servidor)
- Node.js 20 o superior

## Puesta en marcha rápida

```bash
./scripts/iniciar.sh      # base de datos + API (8000) + interfaz (5173)
```

Abra <http://localhost:5173>. Para apagar la base de datos: `./scripts/db_detener.sh`.

## Base de datos propia

El ERP usa **su propio servidor PostgreSQL**, independiente del PostgreSQL del sistema y de
otros proyectos:

- Datos en `basedatos/` (excluida de git), escucha solo en `127.0.0.1:5433`.
- Usuario `techsupply`; bases `techsupply_erp` (desarrollo) y `techsupply_test` (pruebas).
- `scripts/db_iniciar.sh` lo crea la primera vez (genera una contraseña aleatoria y escribe
  `backend/.env` con `DATABASE_URL`, `TEST_DATABASE_URL` y `SECRET_KEY`) y lo inicia después.
- No requiere permisos de administrador.

## Puesta en marcha manual

1. `./scripts/db_iniciar.sh`
2. Backend:

   ```bash
   cd backend
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   python -m app.init_db --demo     # solo la primera vez
   uvicorn app.main:app --port 8000
   ```

   Documentación interactiva de la API: <http://localhost:8000/api/docs>

3. Frontend: `cd frontend && npm install && npm run dev` y abra <http://localhost:5173>.

## Usuarios de demostración (etapa de pruebas)

Todos usan la contraseña **`12345`** (`ADMIN_CONTRASENA` y `DEMO_CONTRASENA` en `backend/.env`).
Se entra con el **puesto** (columna Usuario); ya dentro, el sistema muestra el nombre y el puesto de la persona.
Ordenados por la cadena de mando:

| Usuario | Nombre | Puesto | Rol |
|---|---|---|---|
| `director` | Samuel Maciel | Director general | Administrador |
| `gerente` | Corona | Gerente general | Gerencia |
| `compras` | Julian | Gerente de compras | Compras |
| `contador` | Patricia Lozano | Contadora | Contador |
| `rrhh` | Mónica Fuentes | Coordinadora de RR. HH. | RRHH |
| `almacen` | Jorge Ramírez | Encargado de almacén | Almacen |
| `ventas`, `ventas2` | Diana Torres, Óscar Herrera | Ejecutivos de ventas | Ventas |
| `auxiliar` | Arturo | Auxiliar de almacén | Almacen |

> **Antes del despliegue:** cambie todas las contraseñas y restablezca la política estricta en
> `backend/.env` (`PASSWORD_MIN_LONGITUD=8`, `PASSWORD_POLITICA_ESTRICTA=true`). En esta etapa la
> política está relajada para aceptar contraseñas como `12345`.

## Pruebas

```bash
cd backend
python -m pytest        # usa TEST_DATABASE_URL de backend/.env
```

La base de prueba se **borra y se vuelve a crear** en cada ejecución.

## Notas

- Sin `SMTP_HOST` / `SMS_API_URL`, los correos y SMS se escriben en `backend/storage/*_simulados.log`.
- La cola corre dentro de la API (`WORKER_HABILITADO=true`) o como proceso aparte: `python -m app.worker`.
- En producción con HTTPS use `COOKIE_SEGURA=true` y una `SECRET_KEY` larga y aleatoria.
- Para reiniciar la base de desarrollo: `python -m app.init_db --reset --demo` (borra todo).
