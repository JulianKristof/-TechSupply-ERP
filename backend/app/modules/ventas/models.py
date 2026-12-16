"""Paquete Ventas: Cliente, OrdenVenta, DetalleOV, Factura."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, CatalogoMixin


class Cliente(CatalogoMixin, Base):
    __tablename__ = "cliente"

    rfc: Mapped[str] = mapped_column(String(13), index=True)
    nombre: Mapped[str] = mapped_column(String(150), index=True)
    correo: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    direccion: Mapped[str | None] = mapped_column(String(200))
    limite_credito: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    dias_credito: Mapped[int] = mapped_column(default=0)  # 0 = contado


class EstadoOV:
    CONFIRMADA = "CONFIRMADA"
    FACTURADA = "FACTURADA"
    CANCELADA = "CANCELADA"


class OrdenVenta(Base):
    __tablename__ = "orden_venta"

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("cliente.id"), index=True)
    almacen_id: Mapped[int] = mapped_column(ForeignKey("almacen.id"))
    vendedor_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"), index=True)
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date(), index=True)
    estado: Mapped[str] = mapped_column(String(12), default=EstadoOV.CONFIRMADA, index=True)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    descuento: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    impuestos: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    costo_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    notas: Mapped[str | None] = mapped_column(Text)
    clave_idempotencia: Mapped[str | None] = mapped_column(String(64), unique=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    cliente = relationship("Cliente", lazy="joined")
    almacen = relationship("Almacen", lazy="joined")
    vendedor = relationship("Usuario", lazy="joined")
    detalles: Mapped[list["DetalleOV"]] = relationship(back_populates="orden", cascade="all, delete-orphan",
                                                       lazy="selectin", order_by="DetalleOV.id")


class DetalleOV(Base):
    __tablename__ = "detalle_ov"
    __table_args__ = (CheckConstraint("cantidad > 0", name="ck_detalle_ov_cantidad"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    orden_id: Mapped[int] = mapped_column(ForeignKey("orden_venta.id", ondelete="CASCADE"), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"), index=True)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    descuento_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=Decimal("0"))
    descuento_importe: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    importe: Mapped[Decimal] = mapped_column(Numeric(14, 2))  # neto de descuento, antes de impuestos
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(14, 4))

    orden: Mapped[OrdenVenta] = relationship(back_populates="detalles")
    producto = relationship("Producto", lazy="joined")


class Factura(Base):
    __tablename__ = "factura"

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    orden_venta_id: Mapped[int] = mapped_column(ForeignKey("orden_venta.id"), unique=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("cliente.id"), index=True)
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    impuestos: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    estado: Mapped[str] = mapped_column(String(12), default="VIGENTE")
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    cliente = relationship("Cliente", lazy="joined")
    orden = relationship("OrdenVenta", lazy="joined")
