"""Paquete Recursos Humanos: Empleado, Asistencia, Vacaciones, Nómina."""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Time, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, CatalogoMixin


class Empleado(CatalogoMixin, Base):
    __tablename__ = "empleado"

    numero: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(150), index=True)
    rfc: Mapped[str] = mapped_column(String(13))
    correo: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    departamento: Mapped[str] = mapped_column(String(60), index=True)
    puesto: Mapped[str] = mapped_column(String(80))
    sede: Mapped[str | None] = mapped_column(String(100))
    salario_mensual: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    fecha_ingreso: Mapped[date] = mapped_column(Date)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"), unique=True)


class Asistencia(Base):
    __tablename__ = "asistencia"
    __table_args__ = (UniqueConstraint("empleado_id", "fecha", name="uq_asistencia_dia"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    empleado_id: Mapped[int] = mapped_column(ForeignKey("empleado.id"), index=True)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    hora_entrada: Mapped[time | None] = mapped_column(Time)
    hora_salida: Mapped[time | None] = mapped_column(Time)
    observaciones: Mapped[str | None] = mapped_column(String(200))

    empleado: Mapped[Empleado] = relationship(lazy="joined")


class SolicitudVacaciones(Base):
    __tablename__ = "solicitud_vacaciones"
    __table_args__ = (CheckConstraint("fecha_fin >= fecha_inicio", name="ck_vacaciones_fechas"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    empleado_id: Mapped[int] = mapped_column(ForeignKey("empleado.id"), index=True)
    fecha_inicio: Mapped[date] = mapped_column(Date)
    fecha_fin: Mapped[date] = mapped_column(Date)
    dias: Mapped[int] = mapped_column()
    estado: Mapped[str] = mapped_column(String(10), default="PENDIENTE", index=True)  # PENDIENTE/APROBADA/RECHAZADA
    comentario: Mapped[str | None] = mapped_column(String(300))
    resuelto_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    empleado: Mapped[Empleado] = relationship(lazy="joined")


class Nomina(Base):
    __tablename__ = "nomina"
    __table_args__ = (UniqueConstraint("periodo_inicio", "periodo_fin", name="uq_nomina_periodo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    periodo_inicio: Mapped[date] = mapped_column(Date)
    periodo_fin: Mapped[date] = mapped_column(Date)
    fecha_pago: Mapped[date] = mapped_column(Date)
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    poliza_id: Mapped[int | None] = mapped_column(ForeignKey("poliza.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    detalles: Mapped[list["DetalleNomina"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class DetalleNomina(Base):
    __tablename__ = "detalle_nomina"

    id: Mapped[int] = mapped_column(primary_key=True)
    nomina_id: Mapped[int] = mapped_column(ForeignKey("nomina.id", ondelete="CASCADE"), index=True)
    empleado_id: Mapped[int] = mapped_column(ForeignKey("empleado.id"))
    dias_pagados: Mapped[int] = mapped_column()
    salario_diario: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    faltas: Mapped[int] = mapped_column(default=0)
    percepciones: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    deducciones: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    neto: Mapped[Decimal] = mapped_column(Numeric(14, 2))

    empleado: Mapped[Empleado] = relationship(lazy="joined")
