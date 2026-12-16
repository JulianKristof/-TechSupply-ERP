"""Dependencias de FastAPI: toda solicitud a la API pasa por aquí antes del módulo de negocio.

El token se acepta de dos formas:
- Cookie HttpOnly `erp_token` (navegador). En métodos que modifican datos se exige
  además la cabecera `X-CSRF-Token` igual a la cookie `erp_csrf` (doble envío).
- Cabecera `Authorization: Bearer <token>` (clientes de API, pruebas).
"""
from __future__ import annotations

import secrets
from typing import Callable

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.shared.auth import auth_service
from app.shared.auth.models import Usuario
from app.shared.contexto import completar_contexto
from app.shared.errores import NoAutenticado, SinPermiso

COOKIE_TOKEN = "erp_token"
COOKIE_CSRF = "erp_csrf"
METODOS_SEGUROS = {"GET", "HEAD", "OPTIONS"}


def ip_cliente(request: Request) -> str | None:
    reenviada = request.headers.get("x-forwarded-for")
    if reenviada:
        return reenviada.split(",")[0].strip()[:64]
    return request.client.host if request.client else None


def obtener_token(request: Request) -> tuple[str, bool]:
    cabecera = request.headers.get("authorization", "")
    if cabecera.lower().startswith("bearer "):
        return cabecera[7:].strip(), False
    token = request.cookies.get(COOKIE_TOKEN)
    if token:
        return token, True
    raise NoAutenticado()


def usuario_actual(request: Request, db: Session = Depends(get_db)) -> Usuario:
    token, por_cookie = obtener_token(request)
    usuario, sesion = auth_service.validar_token(db, token)
    if por_cookie and request.method not in METODOS_SEGUROS:
        enviado = request.headers.get("x-csrf-token", "")
        if not enviado or not secrets.compare_digest(enviado, sesion.csrf):
            raise SinPermiso("Token CSRF inválido o ausente")
    completar_contexto(usuario.id, usuario.usuario, ip_cliente(request))
    request.state.usuario = usuario
    return usuario


def requiere(*permisos: str) -> Callable[..., Usuario]:
    """Dependencia que exige al menos uno de los permisos indicados.

    Ejemplo: `usuario = Depends(requiere("ventas.crear"))`.
    """

    def verificador(usuario: Usuario = Depends(usuario_actual)) -> Usuario:
        if not any(auth_service.tiene_permiso(usuario, p) for p in permisos):
            raise SinPermiso(f"Se requiere el permiso: {' o '.join(permisos)}")
        return usuario

    return verificador
