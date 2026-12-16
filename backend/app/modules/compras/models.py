"""Paquete Compras: Proveedor, Requisición, OrdenCompra, DetalleOC, Recepción."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, CatalogoMixin


class Proveedor(CatalogoMixin, Base):
    __tablename__ = "proveedor"

    rfc: Mapped[str] = mapped_column(String(13), unique=True)
    razon_social: Mapped[str] = mapped_column(String(150), index=True)
    contacto: Mapped[str | None] = mapped_column(String(120))
    correo: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    direccion: Mapped[str | None] = mapped_column(String(200))
    dias_credito: Mapped[int] = mapped_column(default=30)


class EstadoOC:
    BORRADOR = "BORRADOR"
    APROBADA = "APROBADA"
    RECIBIDA_PARCIAL = "RECIBIDA_PARCIAL"
    RECIBIDA = "RECIBIDA"
    CANCELADA = "CANCELADA"


class OrdenCompra(Base):
    __tablename__ = "orden_compra"

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    proveedor_id: Mapped[int] = mapped_column(ForeignKey("proveedor.id"), index=True)
    almacen_id: Mapped[int] = mapped_column(ForeignKey("almacen.id"))
    estado: Mapped[str] = mapped_column(String(20), default=EstadoOC.BORRADOR, index=True)
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date(), index=True)
    fecha_entrega_estimada: Mapped[date | None] = mapped_column(Date)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    impuestos: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    notas: Mapped[str | None] = mapped_column(Text)
    creado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    aprobado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    version: Mapped[int] = mapped_column(default=1)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    proveedor = relationship("Proveedor", lazy="joined")
    almacen = relationship("Almacen", lazy="joined")
    detalles: Mapped[list["DetalleOC"]] = relationship(back_populates="orden", cascade="all, delete-orphan",
                                                       lazy="selectin", order_by="DetalleOC.id")


class DetalleOC(Base):
    __tablename__ = "detalle_oc"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="ck_detalle_oc_cantidad"),
        CheckConstraint("cantidad_recibida >= 0 AND cantidad_recibida <= cantidad", name="ck_detalle_oc_recibida"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    orden_id: Mapped[int] = mapped_column(ForeignKey("orden_compra.id", ondelete="CASCADE"), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"), index=True)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    cantidad_recibida: Mapped[Decimal] = mapped_column(Numeric(14, 3), default=Decimal("0"))
    importe: Mapped[Decimal] = mapped_column(Numeric(14, 2))

    orden: Mapped[OrdenCompra] = relationship(back_populates="detalles")
    producto = relationship("Producto", lazy="joined")

    @property
    def pendiente(self) -> Decimal:
        return self.cantidad - self.cantidad_recibida


class Requisicion(Base):
    __tablename__ = "requisicion"

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    solicitante_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    cantidad: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    justificacion: Mapped[str] = mapped_column(String(300))
    estado: Mapped[str] = mapped_column(String(12), default="PENDIENTE", index=True)  # PENDIENTE/APROBADA/RECHAZADA/ORDENADA
    orden_compra_id: Mapped[int | None] = mapped_column(ForeignKey("orden_compra.id"))
    resuelto_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    producto = relationship("Producto", lazy="joined")
    solicitante = relationship("Usuario", foreign_keys=[solicitante_id], lazy="joined")


class Recepcion(Base):
    __tablename__ = "recepcion"

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    orden_id: Mapped[int] = mapped_column(ForeignKey("orden_compra.id"), index=True)
    almacen_id: Mapped[int] = mapped_column(ForeignKey("almacen.id"))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    notas: Mapped[str | None] = mapped_column(Text)
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))

    detalles: Mapped[list["DetalleRecepcion"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class DetalleRecepcion(Base):
    __tablename__ = "detalle_recepcion"
    __table_args__ = (CheckConstraint("cantidad > 0", name="ck_detalle_recepcion_cantidad"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    recepcion_id: Mapped[int] = mapped_column(ForeignKey("recepcion.id", ondelete="CASCADE"), index=True)
    detalle_oc_id: Mapped[int] = mapped_column(ForeignKey("detalle_oc.id"))
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"))
    cantidad: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(14, 4))

    producto = relationship("Producto", lazy="joined")
