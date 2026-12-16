"""Conversión de entidades a valores JSON (para auditoría y exportaciones)."""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from typing import Any

from sqlalchemy import inspect

CAMPOS_SENSIBLES = {"password_hash", "token", "secreto"}


def valor_json(valor: Any) -> Any:
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    if isinstance(valor, Enum):
        return valor.value
    return valor


def entidad_a_dict(entidad: Any) -> dict | None:
    if entidad is None:
        return None
    mapper = inspect(entidad).mapper
    return {
        c.key: valor_json(getattr(entidad, c.key))
        for c in mapper.column_attrs
        if c.key not in CAMPOS_SENSIBLES
    }
