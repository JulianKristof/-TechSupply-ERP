"""Errores de dominio con formato único de respuesta.

Toda respuesta de error tiene la forma:
    {"detalle": "...", "errores": [{"campo": ..., "codigo": ..., "mensaje": ...}]}
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class ErrorCampo:
    campo: str
    codigo: str
    mensaje: str

    def a_dict(self) -> dict:
        return asdict(self)


class ErrorERP(Exception):
    status_code = 400
    detalle = "Solicitud inválida"

    def __init__(self, detalle: str | None = None, errores: list[ErrorCampo] | None = None):
        self.detalle = detalle or self.detalle
        self.errores = errores or []
        super().__init__(self.detalle)

    def cuerpo(self) -> dict:
        return {"detalle": self.detalle, "errores": [e.a_dict() for e in self.errores]}


class ErrorValidacion(ErrorERP):
    status_code = 400
    detalle = "Los datos no son válidos"


class NoAutenticado(ErrorERP):
    status_code = 401
    detalle = "No autenticado"


class SinPermiso(ErrorERP):
    status_code = 403
    detalle = "No tiene permiso para esta operación"


class NoEncontrado(ErrorERP):
    status_code = 404
    detalle = "Registro no encontrado"


class Conflicto(ErrorERP):
    status_code = 409
    detalle = "Conflicto con el estado actual del registro"


class CuentaBloqueada(ErrorERP):
    status_code = 423
    detalle = "La cuenta está bloqueada temporalmente"
