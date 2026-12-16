"""Componente de Búsqueda Avanzada (sección 9.4).

Cualquier listado se filtra, pagina y ordena de la misma forma.

Formato en la URL (GET):
    ?f=campo:operador:valor   (se puede repetir)
    &orden=-fecha,sku         (prefijo «-» = descendente)
    &pagina=1&tamano=20
    &q=texto                  (búsqueda libre sobre los campos de texto declarados)

Operadores: eq (=), ne (≠), gt (>), lt (<), gte (≥), lte (≤), entre (a|b), contiene, en (a|b|c).
Solo se filtra y ordena por campos declarados como permitidos; los valores siempre
viajan como parámetros enlazados (nunca concatenados), lo que evita inyección SQL.
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Generic, Mapping, TypeVar

from fastapi import Query
from sqlalchemy import Select, String, and_, cast, func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql import ColumnElement

from app.config import settings
from app.shared.errores import ErrorCampo, ErrorValidacion

T = TypeVar("T")

OPERADORES = {"eq", "ne", "gt", "lt", "gte", "lte", "entre", "contiene", "en"}


@dataclass
class Filtro:
    campo: str
    operador: str
    valor: Any


@dataclass
class Orden:
    campo: str
    ascendente: bool = True


@dataclass
class Pagina(Generic[T]):
    elementos: list[T]
    total_elementos: int
    total_paginas: int
    pagina_actual: int
    tamano: int

    def mapear(self, funcion) -> "Pagina":
        return Pagina([funcion(e) for e in self.elementos], self.total_elementos, self.total_paginas,
                      self.pagina_actual, self.tamano)

    def a_dict(self) -> dict:
        return {
            "elementos": self.elementos,
            "total_elementos": self.total_elementos,
            "total_paginas": self.total_paginas,
            "pagina_actual": self.pagina_actual,
            "tamano": self.tamano,
        }


@dataclass
class ParametrosBusqueda:
    filtros: list[Filtro] = field(default_factory=list)
    orden: list[Orden] = field(default_factory=list)
    pagina: int = 1
    tamano: int = settings.pagina_defecto
    q: str | None = None


def parsear_filtros(crudos: list[str] | None) -> list[Filtro]:
    filtros: list[Filtro] = []
    errores: list[ErrorCampo] = []
    for crudo in crudos or []:
        partes = crudo.split(":", 2)
        if len(partes) != 3:
            errores.append(ErrorCampo("f", "FILTRO_INVALIDO", f"Formato esperado campo:operador:valor ({crudo})."))
            continue
        campo, operador, valor = partes
        if operador not in OPERADORES:
            errores.append(ErrorCampo("f", "OPERADOR_INVALIDO", f"Operador no soportado: {operador}."))
            continue
        if operador in {"entre", "en"}:
            valor = valor.split("|")
            if operador == "entre" and len(valor) != 2:
                errores.append(ErrorCampo("f", "FILTRO_INVALIDO", "El operador «entre» requiere dos valores a|b."))
                continue
        filtros.append(Filtro(campo, operador, valor))
    if errores:
        raise ErrorValidacion("Filtros de búsqueda inválidos", errores)
    return filtros


def parsear_orden(crudo: str | None) -> list[Orden]:
    if not crudo:
        return []
    return [Orden(p.lstrip("-"), not p.startswith("-")) for p in (s.strip() for s in crudo.split(",")) if p]


def parametros_busqueda(
    f: list[str] | None = Query(default=None, description="Filtro campo:operador:valor (repetible)"),
    orden: str | None = Query(default=None, description="Campos separados por coma; prefijo - = descendente"),
    pagina: int = Query(default=1, ge=1),
    tamano: int = Query(default=settings.pagina_defecto, ge=1),
    q: str | None = Query(default=None, description="Texto libre"),
) -> ParametrosBusqueda:
    """Dependencia de FastAPI reutilizada por todos los listados."""
    return ParametrosBusqueda(parsear_filtros(f), parsear_orden(orden), pagina, tamano, q)


def _convertir(columna: ColumnElement, valor: Any, campo: str) -> Any:
    if isinstance(valor, list):
        return [_convertir(columna, v, campo) for v in valor]
    try:
        tipo = columna.type.python_type
    except (NotImplementedError, AttributeError):
        return valor
    if not isinstance(valor, str) or tipo is str:
        return valor
    try:
        if tipo is bool:
            return valor.lower() in {"1", "true", "si", "sí"}
        if tipo is int:
            return int(valor)
        if tipo is Decimal:
            return Decimal(valor)
        if tipo is float:
            return float(valor)
        if tipo is datetime:
            return datetime.fromisoformat(valor)
        if tipo is date:
            return date.fromisoformat(valor[:10])
    except (ValueError, InvalidOperation):
        raise ErrorValidacion("Filtros de búsqueda inválidos",
                              [ErrorCampo(campo, "VALOR_INVALIDO", f"Valor no válido para {campo}: {valor}.")])
    return valor


def _condicion(columna: ColumnElement, f: Filtro) -> ColumnElement:
    v = _convertir(columna, f.valor, f.campo)
    match f.operador:
        case "eq":
            return columna == v
        case "ne":
            return columna != v
        case "gt":
            return columna > v
        case "lt":
            return columna < v
        case "gte":
            return columna >= v
        case "lte":
            return columna <= v
        case "entre":
            return columna.between(v[0], v[1])
        case "contiene":
            texto = str(f.valor).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            return cast(columna, String).ilike(f"%{texto}%", escape="\\")
        case "en":
            return columna.in_(v)
    raise AssertionError(f.operador)


class ISearchService(ABC, Generic[T]):
    @abstractmethod
    def buscar(self, db: Session, consulta: Select, params: ParametrosBusqueda) -> Pagina[T]: ...

    @abstractmethod
    def contar(self, db: Session, consulta: Select, filtros: list[Filtro]) -> int: ...


class SearchService(ISearchService[T]):
    """Construye la consulta a partir de filtros dinámicos sobre una lista blanca de campos.

    `campos` mapea el nombre público del campo a su columna SQL. `campos_texto` son los
    que participan en la búsqueda libre `q`. `escalares=True` devuelve entidades ORM;
    con False devuelve filas (dict) — útil para reportes.
    """

    def __init__(self, campos: Mapping[str, ColumnElement], campos_texto: list[str] | None = None,
                 orden_defecto: list[Orden] | None = None, escalares: bool = True):
        self.campos = dict(campos)
        self.campos_texto = campos_texto or []
        self.orden_defecto = orden_defecto or []
        self.escalares = escalares

    @classmethod
    def para_modelo(cls, modelo, campos: list[str], campos_texto: list[str] | None = None,
                    orden_defecto: str = "-id", **extra: ColumnElement) -> "SearchService":
        mapa = {c: getattr(modelo, c) for c in campos}
        mapa.update(extra)
        return cls(mapa, campos_texto, parsear_orden(orden_defecto))

    def _columna(self, campo: str) -> ColumnElement:
        if campo not in self.campos:
            raise ErrorValidacion("Filtros de búsqueda inválidos", [
                ErrorCampo(campo, "CAMPO_NO_PERMITIDO",
                           f"No se puede filtrar u ordenar por «{campo}». Permitidos: {', '.join(sorted(self.campos))}.")])
        return self.campos[campo]

    def aplicar_filtros(self, consulta: Select, filtros: list[Filtro], q: str | None = None) -> Select:
        condiciones = [_condicion(self._columna(f.campo), f) for f in filtros]
        if q and self.campos_texto:
            patron = f"%{q.strip()}%"
            condiciones.append(or_(*[self.campos[c].ilike(patron) for c in self.campos_texto]))
        return consulta.where(and_(*condiciones)) if condiciones else consulta

    def contar(self, db, consulta, filtros, q: str | None = None):
        filtrada = self.aplicar_filtros(consulta, filtros, q)
        return db.scalar(select(func.count()).select_from(filtrada.order_by(None).subquery())) or 0

    def buscar(self, db, consulta, params):
        tamano = min(max(params.tamano, 1), settings.pagina_maxima)
        pagina = max(params.pagina, 1)
        filtrada = self.aplicar_filtros(consulta, params.filtros, params.q)
        total = db.scalar(select(func.count()).select_from(filtrada.order_by(None).subquery())) or 0
        orden = params.orden or self.orden_defecto
        for o in orden:
            col = self._columna(o.campo)
            filtrada = filtrada.order_by(col.asc() if o.ascendente else col.desc())
        filtrada = filtrada.limit(tamano).offset((pagina - 1) * tamano)
        resultado = db.execute(filtrada)
        elementos = list(resultado.scalars()) if self.escalares else [dict(r._mapping) for r in resultado]
        return Pagina(elementos, total, math.ceil(total / tamano) if total else 0, pagina, tamano)
