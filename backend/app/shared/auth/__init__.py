"""Componente de Autenticación (sección 9.3).

Responsabilidades: iniciar y cerrar sesión; emitir y renovar tokens JWT; cerrar
sesiones inactivas; bloquear la cuenta tras varios intentos fallidos; verificar
el rol y el permiso de cada operación.

Usa Auditoría (inicios de sesión y fallos) y Notificaciones (aviso de bloqueo).
"""
from __future__ import annotations

import re
import secrets
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.shared.audit import Accion, auditoria
from app.shared.auth.models import Rol, Sesion, Usuario
from app.shared.errores import CuentaBloqueada, ErrorCampo, ErrorValidacion, NoAutenticado
from app.shared.notifications import notificaciones

ALGORITMO = "HS256"
_HASH_FICTICIO = bcrypt.hashpw(b"contrasena-ficticia", bcrypt.gensalt()).decode()


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def hash_contrasena(contrasena: str) -> str:
    return bcrypt.hashpw(contrasena.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()


def verificar_contrasena(contrasena: str, hash_: str) -> bool:
    try:
        return bcrypt.checkpw(contrasena.encode("utf-8"), hash_.encode("utf-8"))
    except ValueError:
        return False


def validar_politica_contrasena(contrasena: str, campo: str = "nueva") -> None:
    """Política: longitud mínima y, si la política es estricta, al menos una letra y un número."""
    errores = []
    if len(contrasena) < settings.password_min_longitud:
        errores.append(ErrorCampo(campo, "CONTRASENA_CORTA",
                                  f"Debe tener al menos {settings.password_min_longitud} caracteres."))
    if settings.password_politica_estricta and (
            not re.search(r"[A-Za-z]", contrasena) or not re.search(r"\d", contrasena)):
        errores.append(ErrorCampo(campo, "CONTRASENA_DEBIL", "Debe combinar letras y números."))
    if errores:
        raise ErrorValidacion("La contraseña no cumple la política", errores)


def permiso_coincide(otorgado: str, requerido: str) -> bool:
    """'*' concede todo; 'ventas.*' concede 'ventas.crear'; '*.consultar' concede 'ventas.consultar'."""
    if otorgado in ("*", requerido):
        return True
    o_mod, _, o_acc = otorgado.partition(".")
    r_mod, _, r_acc = requerido.partition(".")
    return (o_mod in ("*", r_mod)) and (o_acc in ("*", r_acc))


@dataclass
class ResultadoLogin:
    token: str
    csrf: str
    usuario: Usuario
    expira_en: datetime


class IAuthService(ABC):
    @abstractmethod
    def login(self, db: Session, usuario: str, contrasena: str, ip: str | None = None) -> ResultadoLogin: ...

    @abstractmethod
    def logout(self, db: Session, token: str) -> None: ...

    @abstractmethod
    def refrescar_token(self, db: Session, token: str) -> ResultadoLogin: ...

    @abstractmethod
    def validar_token(self, db: Session, token: str) -> tuple[Usuario, Sesion]: ...

    @abstractmethod
    def tiene_permiso(self, usuario: Usuario, permiso: str) -> bool: ...

    @abstractmethod
    def cambiar_contrasena(self, db: Session, usuario: Usuario, actual: str, nueva: str) -> None: ...


class AuthService(IAuthService):
    def _emitir(self, sesion: Sesion, usuario: Usuario) -> ResultadoLogin:
        expira = ahora() + timedelta(minutes=settings.token_minutos)
        token = jwt.encode(
            {"sub": str(usuario.id), "sid": sesion.id, "rol": usuario.rol.nombre, "exp": expira, "iat": ahora()},
            settings.secret_key, algorithm=ALGORITMO,
        )
        return ResultadoLogin(token, sesion.csrf, usuario, expira)

    def login(self, db, usuario, contrasena, ip=None):
        u = db.scalar(select(Usuario).where(Usuario.usuario == usuario.strip().lower()))
        if u is None or not u.activo:
            verificar_contrasena(contrasena, _HASH_FICTICIO)  # tiempo de respuesta similar
            auditoria.registrar(db, Accion.LOGIN_FALLIDO, "Usuario", None, None,
                                {"usuario": usuario[:40], "motivo": "usuario inexistente o inactivo"},
                                usuario_nombre=usuario[:40])
            db.commit()
            raise NoAutenticado("Usuario o contraseña incorrectos")

        if u.bloqueado_hasta and u.bloqueado_hasta > ahora():
            db.rollback()
            raise CuentaBloqueada(f"Cuenta bloqueada hasta {u.bloqueado_hasta.astimezone():%H:%M}. "
                                  "Intente más tarde o contacte al administrador.")

        if not verificar_contrasena(contrasena, u.password_hash):
            u.intentos_fallidos += 1
            auditoria.registrar(db, Accion.LOGIN_FALLIDO, "Usuario", u.id, None,
                                {"intentos": u.intentos_fallidos}, usuario_id=u.id, usuario_nombre=u.usuario)
            if u.intentos_fallidos >= settings.login_max_intentos:
                u.bloqueado_hasta = ahora() + timedelta(minutes=settings.bloqueo_minutos)
                u.intentos_fallidos = 0
                auditoria.registrar(db, Accion.BLOQUEO, "Usuario", u.id, None,
                                    {"bloqueado_hasta": u.bloqueado_hasta.isoformat()},
                                    usuario_id=u.id, usuario_nombre=u.usuario)
                notificaciones.notificar(db, "cuenta_bloqueada", [u.id, "rol:Administrador"],
                                         {"usuario": u.usuario, "minutos": settings.bloqueo_minutos})
                db.commit()
                raise CuentaBloqueada(
                    f"Se superó el número de intentos. La cuenta quedó bloqueada {settings.bloqueo_minutos} minutos.")
            db.commit()
            raise NoAutenticado("Usuario o contraseña incorrectos")

        u.intentos_fallidos = 0
        u.bloqueado_hasta = None
        u.ultimo_acceso = ahora()
        sesion = Sesion(id=str(uuid.uuid4()), usuario_id=u.id, ip=ip, csrf=secrets.token_urlsafe(32))
        db.add(sesion)
        auditoria.registrar(db, Accion.LOGIN, "Usuario", u.id, None, {"sesion": sesion.id},
                            usuario_id=u.id, usuario_nombre=u.usuario)
        db.commit()
        return self._emitir(sesion, u)

    def _decodificar(self, token: str) -> dict:
        try:
            return jwt.decode(token, settings.secret_key, algorithms=[ALGORITMO])
        except jwt.ExpiredSignatureError:
            raise NoAutenticado("La sesión expiró")
        except jwt.InvalidTokenError:
            raise NoAutenticado("Token inválido")

    def validar_token(self, db, token):
        datos = self._decodificar(token)
        sesion = db.get(Sesion, datos.get("sid"))
        if sesion is None or sesion.cerrada_en is not None or str(sesion.usuario_id) != datos.get("sub"):
            raise NoAutenticado("La sesión no es válida")
        momento = ahora()
        if momento - sesion.ultimo_uso > timedelta(minutes=settings.sesion_inactividad_minutos):
            sesion.cerrada_en, sesion.motivo_cierre = momento, "INACTIVIDAD"
            db.commit()
            raise NoAutenticado("La sesión se cerró por inactividad")
        usuario = sesion.usuario
        if not usuario.activo:
            raise NoAutenticado("El usuario está inactivo")
        # Se actualiza el último uso como máximo una vez por minuto para no escribir en cada solicitud.
        if momento - sesion.ultimo_uso > timedelta(minutes=1):
            db.execute(update(Sesion).where(Sesion.id == sesion.id).values(ultimo_uso=momento))
            db.commit()
        return usuario, sesion

    def refrescar_token(self, db, token):
        usuario, sesion = self.validar_token(db, token)
        return self._emitir(sesion, usuario)

    def logout(self, db, token):
        try:
            datos = jwt.decode(token, settings.secret_key, algorithms=[ALGORITMO],
                               options={"verify_exp": False})
        except jwt.InvalidTokenError:
            return
        sesion = db.get(Sesion, datos.get("sid"))
        if sesion and sesion.cerrada_en is None:
            sesion.cerrada_en, sesion.motivo_cierre = ahora(), "LOGOUT"
            auditoria.registrar(db, Accion.LOGOUT, "Usuario", sesion.usuario_id, None, {"sesion": sesion.id},
                                usuario_id=sesion.usuario_id, usuario_nombre=sesion.usuario.usuario)
            db.commit()

    def tiene_permiso(self, usuario, permiso):
        return any(permiso_coincide(p, permiso) for p in usuario.rol.codigos_permiso)

    def cambiar_contrasena(self, db, usuario, actual, nueva):
        if not verificar_contrasena(actual, usuario.password_hash):
            raise ErrorValidacion(errores=[ErrorCampo("actual", "CONTRASENA_INCORRECTA",
                                                      "La contraseña actual no es correcta.")])
        validar_politica_contrasena(nueva)
        usuario.password_hash = hash_contrasena(nueva)
        usuario.version += 1
        auditoria.registrar(db, Accion.ACTUALIZAR, "Usuario", usuario.id, None, {"cambio": "contraseña"})
        db.commit()

    def cerrar_sesiones_inactivas(self, db: Session) -> int:
        limite = ahora() - timedelta(minutes=settings.sesion_inactividad_minutos)
        r = db.execute(update(Sesion).where(Sesion.cerrada_en.is_(None), Sesion.ultimo_uso < limite)
                       .values(cerrada_en=ahora(), motivo_cierre="INACTIVIDAD"))
        db.commit()
        return r.rowcount or 0


auth_service = AuthService()

__all__ = ["auth_service", "AuthService", "IAuthService", "Usuario", "Rol", "Sesion", "hash_contrasena",
           "validar_politica_contrasena", "permiso_coincide"]
