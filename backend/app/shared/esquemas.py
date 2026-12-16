"""Bases de esquemas Pydantic compartidas."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Entrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Salida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SalidaCatalogo(Salida):
    id: int
    activo: bool
    version: int
    creado_en: datetime | None = None
