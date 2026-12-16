"""Punto de entrada de la API REST del ERP TechSupply.

Capas (sección 8): Presentación (React) → API / servicios web (este archivo y los
routers) → Lógica de negocio (services) → Acceso a datos (SQLAlchemy) → PostgreSQL.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from decimal import Decimal

from fastapi import FastAPI, Request
from fastapi.encoders import ENCODERS_BY_TYPE
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

import app.models  # noqa: F401  (registra todas las tablas)
from app.config import settings
from app.database import engine
from app.modules.compras.router import router as compras_router
from app.modules.contabilidad.router import router as contabilidad_router
from app.modules.inventario.router import router as inventario_router
from app.modules.reportes.definiciones import registrar_definiciones
from app.modules.reportes.router import router as reportes_router
from app.modules.rrhh.router import router as rrhh_router
from app.modules.seguridad.router import router as seguridad_router
from app.modules.ventas.router import router as ventas_router
from app.shared.auth.router import router as auth_router
from app.shared.auth.deps import ip_cliente
from app.shared.contexto import ContextoSolicitud, establecer_contexto
from app.shared.errores import ErrorERP

# Los importes viajan como texto ("1234.50") para no perder precisión con números flotantes.
ENCODERS_BY_TYPE[Decimal] = str

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("erp")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    registrar_definiciones()
    detener = None
    if settings.worker_habilitado:
        from app.worker import iniciar_en_hilo
        detener = iniciar_en_hilo()
    yield
    if detener:
        detener.set()


app = FastAPI(
    title="ERP TechSupply Solutions",
    version="1.0.0",
    description="API REST del ERP: compras, inventario, ventas, contabilidad, recursos humanos y reportes.",
    lifespan=ciclo_de_vida,
    docs_url="/api/docs" if settings.docs_habilitados else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if settings.docs_habilitados else None,
)

app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origenes, allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token", "Idempotency-Key"],
)


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    establecer_contexto(ContextoSolicitud(ip=ip_cliente(request)))  # un contexto nuevo por solicitud
    respuesta = await call_next(request)
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.path.startswith("/api/") and not request.url.path.startswith("/api/docs"):
        respuesta.headers.setdefault("Cache-Control", "no-store")
    return respuesta


# ------------------------------------------------------------------ formato único de errores
@app.exception_handler(ErrorERP)
async def manejar_error_erp(_: Request, exc: ErrorERP):
    return JSONResponse(exc.cuerpo(), status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def manejar_validacion(_: Request, exc: RequestValidationError):
    """Los errores de formato de Pydantic también se devuelven como HTTP 400 con {campo, codigo, mensaje}."""
    errores = []
    for e in exc.errors():
        ubicacion = [str(p) for p in e.get("loc", ()) if p not in ("body", "query", "path", "header")]
        campo = ""
        for p in ubicacion:
            campo += f"[{p}]" if p.isdigit() else (f".{p}" if campo else p)
        errores.append({"campo": campo or "solicitud", "codigo": e.get("type", "invalido").upper(),
                        "mensaje": e.get("msg", "Valor no válido")})
    return JSONResponse({"detalle": "Los datos no son válidos", "errores": errores}, status_code=400)


@app.exception_handler(IntegrityError)
async def manejar_integridad(_: Request, exc: IntegrityError):
    """Última línea de defensa: restricciones de la BD (RNF-06)."""
    log.warning("Restricción de integridad: %s", exc.orig)
    return JSONResponse({"detalle": "La operación viola una restricción de integridad de los datos.",
                         "errores": [{"campo": "", "codigo": "INTEGRIDAD", "mensaje": str(exc.orig).split("\n")[0]}]},
                        status_code=409)


for r in (auth_router, seguridad_router, inventario_router, compras_router, ventas_router, contabilidad_router,
          rrhh_router, reportes_router):
    app.include_router(r)


@app.get("/api/salud", tags=["Sistema"], summary="Verificación de disponibilidad (monitoreo, RNF-01)")
def salud():
    with engine.connect() as c:
        c.execute(text("SELECT 1"))
    return {"estado": "ok", "base_de_datos": "ok"}
