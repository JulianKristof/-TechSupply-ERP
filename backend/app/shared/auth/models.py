"""Paquete Seguridad (transversal): Usuario, Rol, Permiso, Sesión."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, CatalogoMixin

rol_permiso = Table(
    "rol_permiso",
    Base.metadata,
    Column("rol_id", ForeignKey("rol.id", ondelete="CASCADE"), primary_key=True),
    Column("permiso_id", ForeignKey("permiso.id", ondelete="CASCADE"), primary_key=True),
)


class Permiso(Base):
    __tablename__ = "permiso"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(60), unique=True)  # p. ej. "ventas.crear", "compras.*", "*"
    descripcion: Mapped[str] = mapped_column(String(200), default="")


class Rol(CatalogoMixin, Base):
    __tablename__ = "rol"

    nombre: Mapped[str] = mapped_column(String(40), unique=True)
    descripcion: Mapped[str] = mapped_column(String(200), default="")
    permisos: Mapped[list[Permiso]] = relationship(secondary=rol_permiso, lazy="selectin")

    @property
    def codigos_permiso(self) -> set[str]:
        return {p.codigo for p in self.permisos}


class Usuario(CatalogoMixin, Base):
    __tablename__ = "usuario"

    usuario: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(100))
    rol_id: Mapped[int] = mapped_column(ForeignKey("rol.id"))
    intentos_fallidos: Mapped[int] = mapped_column(default=0)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Preferencias de notificación (9.7)
    recibir_email: Mapped[bool] = mapped_column(default=True)
    recibir_sms: Mapped[bool] = mapped_column(default=False)

    rol: Mapped[Rol] = relationship(lazy="joined")


class Sesion(Base):
    __tablename__ = "sesion"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), index=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ultimo_uso: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cerrada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    motivo_cierre: Mapped[str | None] = mapped_column(String(30))
    ip: Mapped[str | None] = mapped_column(String(64))
    csrf: Mapped[str] = mapped_column(String(64))

    usuario: Mapped[Usuario] = relationship(lazy="joined")
