
# TechSupply Solutions — Sistema ERP

Sistema de planificación de recursos empresariales (ERP) desarrollado para centralizar y automatizar los procesos operativos, administrativos y financieros de una distribuidora de componentes electrónicos y suministros informáticos.

## Información académica

- **Universidad:** Universidad Veracruzana
- **Asignatura:** Diseño de Software
- **Docente:** Oscar Pulido Prieto
- **Versión:** 1.0
- **Entrega:** Diciembre de 2026

### Integrantes

- Julián Kristof Márquez Morales
- Angel Jesús Moreno Corona
- Arturo Carrera Huerta
- Samuel Maciel Villa

## Objetivo

Integrar los procesos empresariales mediante una plataforma centralizada que facilite la gestión de información, reduzca errores operativos y permita la toma de decisiones basada en datos.

## Tecnologías utilizadas

| Tecnología | Función |
|---|---|
| React | Interfaz de usuario |
| Vite | Entorno de desarrollo frontend |
| Python | Lógica de negocio |
| FastAPI | API REST |
| SQLAlchemy | Acceso a datos |
| PostgreSQL | Base de datos relacional |
| JWT | Autenticación |
| Pytest | Pruebas automatizadas |
| Swagger / OpenAPI | Documentación de la API |
| Git y GitHub | Control de versiones |

## Módulos del sistema

- Gestión de datos maestros.
- Compras y proveedores.
- Inventario y almacenes.
- Ventas y clientes.
- Contabilidad.
- Recursos humanos.
- Reportes e indicadores.
- Seguridad, auditoría y notificaciones.

## Arquitectura del sistema

El ERP utiliza una arquitectura monolítica modular, organizada en capas y documentada mediante el modelo arquitectónico 4+1.

Flujo general:

Frontend → API REST → Servicios de negocio → Acceso a datos → PostgreSQL.

### Componentes reutilizables

1. Autenticación y autorización.
2. Búsqueda avanzada.
3. Generación de reportes.
4. Auditoría.
5. Notificaciones.
6. Validación de datos.
7. Operaciones CRUD.

## Estructura del proyecto

```text
TechSupply-ERP/
├── backend/
│   ├── app/
│   │   ├── modules/
│   │   ├── shared/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── init_db.py
│   │   ├── worker.py
│   │   └── main.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── public/
│   └── package.json
├── scripts/
├── .gitignore
└── README.md
```

## Requisitos de instalación

Entorno utilizado para la validación del proyecto:

- Windows 11.
- Procesador Intel.
- Memoria RAM de 8 GB.
- Almacenamiento disponible de 100 GB.
- Python 3.12.
- Node.js 22.x.
- PostgreSQL 18.x.
- Visual Studio Code.
- Git.

## Instalación y configuración en Windows

### 1. Clonar el repositorio

```powershell
git clone https://github.com/JulianKristof/-TechSupply-ERP.git
cd ./-TechSupply-ERP
```

### 2. Configurar PostgreSQL

Desde pgAdmin, utilizando una cuenta administradora, ejecutar individualmente las siguientes instrucciones si el usuario y las bases todavía no existen.

```sql
CREATE USER techsupply WITH PASSWORD 'TU_CLAVE_PRIVADA';
CREATE DATABASE techsupply_erp OWNER techsupply;
CREATE DATABASE techsupply_test OWNER techsupply;
```

Sustituir la contraseña de ejemplo por una contraseña propia.

La base de datos techsupply_test debe utilizarse exclusivamente para pruebas.

### 3. Configurar el backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

El archivo .env debe configurarse con las credenciales correspondientes al servidor PostgreSQL.

```ini
DATABASE_URL=postgresql+psycopg://techsupply:TU_CLAVE@localhost:5432/techsupply_erp
TEST_DATABASE_URL=postgresql+psycopg://techsupply:TU_CLAVE@localhost:5432/techsupply_test
SECRET_KEY=TU_CLAVE_SECRETA_ALEATORIA
ADMIN_CONTRASENA=TU_CLAVE_ADMINISTRADOR
DEMO_CONTRASENA=TU_CLAVE_DEMO
PASSWORD_MIN_LONGITUD=8
PASSWORD_POLITICA_ESTRICTA=true
```

Generar una clave secreta aleatoria mediante:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Conservar las demás variables del archivo de configuración original.

### 4. Inicializar la base de datos

```powershell
.\.venv\Scripts\python.exe -m app.init_db --demo
```

### 5. Iniciar FastAPI

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 6. Iniciar el frontend

Abrir una segunda terminal desde la carpeta principal del proyecto.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

### 7. Acceder al sistema

| Servicio | Dirección |
|---|---|
| Sistema ERP | http://localhost:5173 |
| Swagger | http://localhost:8000/api/docs |
| OpenAPI | http://localhost:8000/api/openapi.json |
| Estado del servidor | http://localhost:8000/api/salud |

## Instalación en Linux

El proyecto también incluye scripts para iniciar el entorno local desde Linux.

```bash
./scripts/iniciar.sh
```

Revisar las credenciales y variables de entorno generadas antes de utilizar el sistema.

## Usuarios y roles

| Usuario | Rol |
|---|---|
| director | Administrador |
| gerente | Gerencia |
| compras | Compras |
| almacen | Almacén |
| ventas | Ventas |
| ventas2 | Ventas |
| contador | Contabilidad |
| rrhh | Recursos humanos |
| auxiliar | Almacén |

Las contraseñas iniciales se establecen mediante las variables de entorno al inicializar los usuarios. No deben publicarse en el repositorio.

## Pruebas automatizadas

El sistema cuenta con pruebas de autenticación, componentes reutilizables, integración y reglas de negocio.

Desde la carpeta backend:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest-cov
.\.venv\Scripts\python.exe -m pytest -v --cov=app --cov-report=term-missing --cov-report=html --cov-report=xml
```

**Advertencia:** verificar previamente que TEST_DATABASE_URL apunte exclusivamente a la base de pruebas, porque pytest elimina y recrea sus tablas.

### Resultados de validación

| Indicador | Resultado |
|---|---:|
| Pruebas ejecutadas | 48 |
| Pruebas aprobadas | 48 |
| Pruebas fallidas | 0 |
| Cobertura de líneas del backend | 90.25% |
| Tiempo de ejecución | 27.56 segundos |
| Cobertura mínima solicitada | 70% |
| Tablas relacionales | 36 |
| Rutas de API REST | 66 |
| Operaciones HTTP | 98 |

Resultados correspondientes a la ejecución local documentada del proyecto.

## Documentación

Los entregables del proyecto son:

1. Documentación arquitectónica (SRS, SAD y UML).
2. Manual técnico.
3. Manual de usuario.
4. Pruebas y validación.
5. Especificación OpenAPI.
6. Esquema de la base de datos.
7. Presentación ejecutiva.

## Seguridad y buenas prácticas

- Protección de credenciales mediante variables de entorno.
- Autenticación mediante JWT.
- Control de acceso basado en roles y permisos.
- Validación centralizada de datos.
- Auditoría de operaciones.
- Transacciones para proteger la integridad de los datos.
- Separación de las bases de desarrollo y pruebas.
- Exclusión de archivos privados mediante .gitignore.

Para un despliegue en producción se requiere configurar HTTPS, contraseñas seguras, respaldos periódicos y los servicios externos correspondientes.

## Alcance y mejoras futuras

El sistema integra los principales procesos empresariales definidos para el proyecto académico.

Se consideran mejoras futuras la integración logística externa, el soporte fiscal completo, el control presupuestario avanzado y la validación de rendimiento bajo la carga objetivo.

## Estado del proyecto

Versión académica para entrega final.

Desarrollado como parte de la asignatura Diseño de Software de la Universidad Veracruzana.
