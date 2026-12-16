"""Conexión a PostgreSQL y unidad de trabajo por solicitud."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from sqlalchemy import DateTime, Numeric, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, pool_size=10, max_overflow=20)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Tipos reutilizables
Dinero = Annotated[Decimal, mapped_column(Numeric(14, 2))]
Cantidad = Annotated[Decimal, mapped_column(Numeric(14, 3))]
FechaHora = Annotated[datetime, mapped_column(DateTime(timezone=True))]


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CatalogoMixin(TimestampMixin):
    """Columnas comunes de las entidades de catálogo (9.9).

    - activo: borrado lógico para conservar el historial.
    - version: control optimista de concurrencia.
    """

    id: Mapped[int] = mapped_column(primary_key=True)
    activo: Mapped[bool] = mapped_column(default=True, server_default="true")
    version: Mapped[int] = mapped_column(default=1, server_default="1")
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
