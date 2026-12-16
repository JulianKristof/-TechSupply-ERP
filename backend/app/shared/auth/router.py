from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.shared.auth import ResultadoLogin, auth_service
from app.shared.auth.deps import COOKIE_CSRF, COOKIE_TOKEN, ip_cliente, obtener_token, usuario_actual
from app.shared.auth.models import Usuario

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


class LoginEntrada(BaseModel):
    usuario: str = Field(min_length=1, max_length=40)
    contrasena: str = Field(min_length=1, max_length=200)


class CambioContrasena(BaseModel):
    actual: str
    nueva: str = Field(max_length=200)


def perfil(usuario: Usuario) -> dict:
    return {
        "id": usuario.id,
        "usuario": usuario.usuario,
        "nombre": usuario.nombre,
        "correo": usuario.correo,
        "rol": usuario.rol.nombre,
        "permisos": sorted(usuario.rol.codigos_permiso),
    }


def _respuesta_sesion(response: Response, r: ResultadoLogin) -> dict:
    edad = settings.sesion_inactividad_minutos * 60 * 4
    response.set_cookie(COOKIE_TOKEN, r.token, httponly=True, secure=settings.cookie_segura,
                        samesite="strict", max_age=edad, path="/api")
    response.set_cookie(COOKIE_CSRF, r.csrf, httponly=False, secure=settings.cookie_segura,
                        samesite="strict", max_age=edad, path="/")
    return {"token": r.token, "csrf": r.csrf, "expira_en": r.expira_en.isoformat(), "usuario": perfil(r.usuario)}


@router.post("/login")
def login(datos: LoginEntrada, request: Request, response: Response, db: Session = Depends(get_db)):
    return _respuesta_sesion(response, auth_service.login(db, datos.usuario, datos.contrasena, ip_cliente(request)))


@router.post("/refrescar")
def refrescar(request: Request, response: Response, db: Session = Depends(get_db),
              _: Usuario = Depends(usuario_actual)):
    token, _cookie = obtener_token(request)
    return _respuesta_sesion(response, auth_service.refrescar_token(db, token))


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    try:
        token, _cookie = obtener_token(request)
        auth_service.logout(db, token)
    except Exception:
        pass
    response.delete_cookie(COOKIE_TOKEN, path="/api")
    response.delete_cookie(COOKIE_CSRF, path="/")
    response.status_code = 204
    return response


@router.get("/yo")
def yo(usuario: Usuario = Depends(usuario_actual)):
    return perfil(usuario)


@router.post("/cambiar-contrasena", status_code=204)
def cambiar_contrasena(datos: CambioContrasena, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(usuario_actual)):
    auth_service.cambiar_contrasena(db, usuario, datos.actual, datos.nueva)
    return Response(status_code=204)
