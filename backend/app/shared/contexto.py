"""Contexto de la solicitud en curso (usuario e IP) para Auditoría y Notificaciones.

Un middleware crea un objeto por solicitud y lo coloca en una ContextVar. La dependencia
de autenticación completa sus campos (mutando el mismo objeto), de modo que el valor es
visible aunque FastAPI ejecute la dependencia y el endpoint en hilos distintos.
"""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass


@dataclass
class ContextoSolicitud:
    usuario_id: int | None = None
    usuario_nombre: str | None = None
    ip: str | None = None


_contexto: ContextVar[ContextoSolicitud | None] = ContextVar("contexto_solicitud", default=None)


def contexto_actual() -> ContextoSolicitud:
    return _contexto.get() or ContextoSolicitud()


def establecer_contexto(ctx: ContextoSolicitud) -> None:
    _contexto.set(ctx)


def completar_contexto(usuario_id: int, usuario_nombre: str, ip: str | None) -> None:
    ctx = _contexto.get()
    if ctx is None:
        establecer_contexto(ContextoSolicitud(usuario_id, usuario_nombre, ip))
    else:
        ctx.usuario_id, ctx.usuario_nombre, ctx.ip = usuario_id, usuario_nombre, ip
