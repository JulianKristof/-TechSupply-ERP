"""Componente de Auditoría (sección 9.6).

- Registra quién hizo cada cambio, cuándo, desde qué IP y qué valores modificó.
- Se guarda en la MISMA sesión/transacción que el cambio: no existe un cambio sin su registro.
- La tabla es de solo inserción: un trigger de PostgreSQL rechaza UPDATE y DELETE.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from sqlalchemy import DDL, BigInteger, DateTime, String, event, func, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base
from app.shared.contexto import contexto_actual
from app.shared.serializacion import entidad_a_dict


class Accion:
    CREAR = "CREAR"
    ACTUALIZAR = "ACTUALIZAR"
    ELIMINAR = "ELIMINAR"
    LOGIN = "LOGIN"
    LOGIN_FALLIDO = "LOGIN_FALLIDO"
    LOGOUT = "LOGOUT"
    BLOQUEO = "BLOQUEO"
    OPERACION = "OPERACION"  # operaciones de negocio (confirmar venta, recibir compra, etc.)


class RegistroAuditoria(Base):
    __tablename__ = "registro_auditoria"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    usuario_id: Mapped[int | None] = mapped_column(index=True)
    usuario_nombre: Mapped[str | None] = mapped_column(String(120))
    ip: Mapped[str | None] = mapped_column(String(64))
    accion: Mapped[str] = mapped_column(String(20), index=True)
    entidad: Mapped[str] = mapped_column(String(60), index=True)
    id_entidad: Mapped[str | None] = mapped_column(String(40), index=True)
    valor_anterior: Mapped[dict | None] = mapped_column(JSONB)
    valor_nuevo: Mapped[dict | None] = mapped_column(JSONB)


# Solo inserción: se rechaza cualquier modificación o borrado a nivel de base de datos.
event.listen(
    RegistroAuditoria.__table__,
    "after_create",
    DDL(
        """
        CREATE OR REPLACE FUNCTION auditoria_solo_insercion() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'La bitácora de auditoría no se puede modificar ni borrar';
        END; $$ LANGUAGE plpgsql;
        CREATE TRIGGER trg_auditoria_solo_insercion
            BEFORE UPDATE OR DELETE ON registro_auditoria
            FOR EACH ROW EXECUTE FUNCTION auditoria_solo_insercion();
        """
    ),
)

CAMPOS_FILTRO = {"fecha", "usuario_id", "usuario_nombre", "accion", "entidad", "id_entidad", "ip"}


class IAuditService(ABC):
    @abstractmethod
    def registrar(self, db: Session, accion: str, entidad: str, id_entidad: Any = None,
                  valor_anterior: dict | None = None, valor_nuevo: dict | None = None,
                  usuario_id: int | None = None, usuario_nombre: str | None = None) -> RegistroAuditoria: ...

    @abstractmethod
    def consultar_historial(self, db: Session, entidad: str, id_entidad: Any) -> list[RegistroAuditoria]: ...


class AuditService(IAuditService):
    def registrar(self, db, accion, entidad, id_entidad=None, valor_anterior=None, valor_nuevo=None,
                  usuario_id=None, usuario_nombre=None):
        ctx = contexto_actual()
        registro = RegistroAuditoria(
            usuario_id=usuario_id if usuario_id is not None else ctx.usuario_id,
            usuario_nombre=usuario_nombre if usuario_nombre is not None else ctx.usuario_nombre,
            ip=ctx.ip,
            accion=accion,
            entidad=entidad,
            id_entidad=None if id_entidad is None else str(id_entidad),
            valor_anterior=valor_anterior,
            valor_nuevo=valor_nuevo,
        )
        db.add(registro)  # misma transacción que el cambio
        return registro

    def registrar_entidad(self, db: Session, accion: str, entidad_obj: Any, anterior: dict | None = None):
        """Atajo: registra un cambio a partir de la instancia ORM."""
        db.flush()
        return self.registrar(db, accion, type(entidad_obj).__name__, getattr(entidad_obj, "id", None),
                              anterior, entidad_a_dict(entidad_obj))

    def consultar_historial(self, db, entidad, id_entidad):
        return list(db.scalars(
            select(RegistroAuditoria)
            .where(RegistroAuditoria.entidad == entidad, RegistroAuditoria.id_entidad == str(id_entidad))
            .order_by(RegistroAuditoria.fecha, RegistroAuditoria.id)
        ))


auditoria = AuditService()
