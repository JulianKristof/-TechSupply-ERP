"""Componente de Validación (sección 9.8).

Cada regla es una clase pequeña y reutilizable; cada entidad combina las reglas
que necesita en un `Validador`. Los errores se devuelven en un formato único
(campo, código, mensaje) y la API responde con HTTP 400.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Callable, Generic, Iterable, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.shared.errores import ErrorCampo, ErrorValidacion

T = TypeVar("T")


def obtener(objeto: Any, campo: str) -> Any:
    if isinstance(objeto, dict):
        return objeto.get(campo)
    return getattr(objeto, campo, None)


@dataclass
class ContextoValidacion:
    """Información adicional que algunas reglas necesitan (sesión de BD, id en edición, etc.)."""

    db: Session | None = None
    id_actual: Any = None
    extra: dict = field(default_factory=dict)


@dataclass
class ResultadoValidacion:
    valido: bool = True
    errores: list[ErrorCampo] = field(default_factory=list)

    def agregar(self, campo: str, codigo: str, mensaje: str) -> None:
        self.valido = False
        self.errores.append(ErrorCampo(campo, codigo, mensaje))

    def unir(self, otro: "ResultadoValidacion") -> "ResultadoValidacion":
        for e in otro.errores:
            self.agregar(e.campo, e.codigo, e.mensaje)
        return self

    def lanzar_si_invalido(self) -> None:
        if not self.valido:
            raise ErrorValidacion(errores=self.errores)


class Regla(ABC):
    @abstractmethod
    def evaluar(self, objeto: Any, contexto: ContextoValidacion, resultado: ResultadoValidacion) -> None: ...


class IValidator(ABC, Generic[T]):
    @abstractmethod
    def validar(self, objeto: T, contexto: ContextoValidacion | None = None) -> ResultadoValidacion: ...


class Validador(IValidator[T]):
    """Combina reglas. Las reglas se evalúan todas para devolver todos los errores juntos."""

    def __init__(self, *reglas: Regla):
        self.reglas: list[Regla] = list(reglas)

    def con(self, *reglas: Regla) -> "Validador[T]":
        return Validador(*self.reglas, *reglas)

    def validar(self, objeto: T, contexto: ContextoValidacion | None = None) -> ResultadoValidacion:
        contexto = contexto or ContextoValidacion()
        resultado = ResultadoValidacion()
        for regla in self.reglas:
            regla.evaluar(objeto, contexto, resultado)
        return resultado


def _vacio(valor: Any) -> bool:
    return valor is None or (isinstance(valor, str) and not valor.strip())


# ---------------------------------------------------------------- formato
class Obligatorio(Regla):
    def __init__(self, *campos: str):
        self.campos = campos

    def evaluar(self, objeto, contexto, resultado):
        for campo in self.campos:
            if _vacio(obtener(objeto, campo)):
                resultado.agregar(campo, "OBLIGATORIO", "El campo es obligatorio.")


class Longitud(Regla):
    def __init__(self, campo: str, minimo: int = 0, maximo: int | None = None):
        self.campo, self.minimo, self.maximo = campo, minimo, maximo

    def evaluar(self, objeto, contexto, resultado):
        valor = obtener(objeto, self.campo)
        if _vacio(valor):
            return
        n = len(str(valor).strip())
        if n < self.minimo:
            resultado.agregar(self.campo, "LONGITUD_MINIMA", f"Debe tener al menos {self.minimo} caracteres.")
        if self.maximo is not None and n > self.maximo:
            resultado.agregar(self.campo, "LONGITUD_MAXIMA", f"Debe tener como máximo {self.maximo} caracteres.")


class Patron(Regla):
    def __init__(self, campo: str, patron: str, codigo: str = "FORMATO", mensaje: str = "El formato no es válido."):
        self.campo, self.regex, self.codigo, self.mensaje = campo, re.compile(patron), codigo, mensaje

    def evaluar(self, objeto, contexto, resultado):
        valor = obtener(objeto, self.campo)
        if _vacio(valor):
            return
        if not self.regex.fullmatch(str(valor).strip()):
            resultado.agregar(self.campo, self.codigo, self.mensaje)


class Rango(Regla):
    """Valor numérico dentro de [minimo, maximo]. `exclusivo_min` permite expresar «mayor que cero»."""

    def __init__(self, campo: str, minimo: Any = None, maximo: Any = None, exclusivo_min: bool = False,
                 mensaje: str | None = None):
        self.campo, self.minimo, self.maximo, self.exclusivo_min, self.mensaje = (
            campo, minimo, maximo, exclusivo_min, mensaje)

    def evaluar(self, objeto, contexto, resultado):
        valor = obtener(objeto, self.campo)
        if valor is None:
            return
        if self.minimo is not None:
            fuera = valor <= self.minimo if self.exclusivo_min else valor < self.minimo
            if fuera:
                signo = "mayor que" if self.exclusivo_min else "mayor o igual a"
                resultado.agregar(self.campo, "RANGO_MINIMO", self.mensaje or f"Debe ser {signo} {self.minimo}.")
        if self.maximo is not None and valor > self.maximo:
            resultado.agregar(self.campo, "RANGO_MAXIMO", self.mensaje or f"Debe ser menor o igual a {self.maximo}.")


class CantidadPositiva(Rango):
    def __init__(self, campo: str = "cantidad"):
        super().__init__(campo, minimo=Decimal("0"), exclusivo_min=True, mensaje="La cantidad debe ser mayor que cero.")


# RFC mexicano: 3 letras (moral) o 4 (física), fecha AAMMDD y homoclave de 3 caracteres.
RFC_REGEX = r"[A-ZÑ&]{3,4}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z\d]{2}[A\d]"


class Rfc(Patron):
    def __init__(self, campo: str = "rfc"):
        super().__init__(campo, RFC_REGEX, "RFC_INVALIDO", "El RFC no tiene un formato válido.")

    def evaluar(self, objeto, contexto, resultado):
        valor = obtener(objeto, self.campo)
        if isinstance(valor, str) and not _vacio(valor) and not self.regex.fullmatch(valor.strip().upper()):
            resultado.agregar(self.campo, self.codigo, self.mensaje)


class Correo(Patron):
    def __init__(self, campo: str = "correo"):
        super().__init__(campo, r"[^@\s]+@[^@\s]+\.[^@\s]+", "CORREO_INVALIDO", "El correo no es válido.")


# ---------------------------------------------------------------- negocio genéricas
class Unico(Regla):
    """El valor no debe repetirse en la tabla (por ejemplo, SKU único)."""

    def __init__(self, modelo, campo: str, codigo: str | None = None, mensaje: str | None = None,
                 sin_mayusculas: bool = True):
        self.modelo, self.campo = modelo, campo
        self.codigo = codigo or f"{campo.upper()}_DUPLICADO"
        self.mensaje = mensaje or "Ya existe un registro con este valor."
        self.sin_mayusculas = sin_mayusculas

    def evaluar(self, objeto, contexto, resultado):
        valor = obtener(objeto, self.campo)
        if _vacio(valor) or contexto.db is None:
            return
        columna = getattr(self.modelo, self.campo)
        condicion = func.lower(columna) == str(valor).strip().lower() if self.sin_mayusculas else columna == valor
        consulta = select(self.modelo.id).where(condicion)
        if contexto.id_actual is not None:
            consulta = consulta.where(self.modelo.id != contexto.id_actual)
        if contexto.db.execute(consulta.limit(1)).first():
            resultado.agregar(self.campo, self.codigo, self.mensaje)


class FechasOrdenadas(Regla):
    def __init__(self, inicio: str, fin: str, permitir_pasado: bool = True):
        self.inicio, self.fin, self.permitir_pasado = inicio, fin, permitir_pasado

    def evaluar(self, objeto, contexto, resultado):
        a, b = obtener(objeto, self.inicio), obtener(objeto, self.fin)
        if a is None or b is None:
            return
        if b < a:
            resultado.agregar(self.fin, "FECHAS_INVALIDAS", "La fecha final no puede ser anterior a la inicial.")
        if not self.permitir_pasado and a < date.today():
            resultado.agregar(self.inicio, "FECHA_PASADA", "La fecha no puede estar en el pasado.")


class ReglaFuncion(Regla):
    """Adapta una función `f(objeto, contexto) -> (campo, codigo, mensaje) | None` a una regla."""

    def __init__(self, funcion: Callable[[Any, ContextoValidacion], Iterable[tuple[str, str, str]] | None]):
        self.funcion = funcion

    def evaluar(self, objeto, contexto, resultado):
        errores = self.funcion(objeto, contexto)
        for campo, codigo, mensaje in errores or []:
            resultado.agregar(campo, codigo, mensaje)


class ParaCada(Regla):
    """Aplica un validador a cada elemento de una lista (por ejemplo, las líneas de una orden)."""

    def __init__(self, campo: str, validador: Validador):
        self.campo, self.validador = campo, validador

    def evaluar(self, objeto, contexto, resultado):
        elementos = obtener(objeto, self.campo) or []
        if not elementos:
            resultado.agregar(self.campo, "LISTA_VACIA", "Debe incluir al menos un elemento.")
        for i, elemento in enumerate(elementos):
            for e in self.validador.validar(elemento, contexto).errores:
                resultado.agregar(f"{self.campo}[{i}].{e.campo}", e.codigo, e.mensaje)


def validar_o_lanzar(validador: IValidator, objeto: Any, contexto: ContextoValidacion | None = None) -> None:
    validador.validar(objeto, contexto).lanzar_si_invalido()
