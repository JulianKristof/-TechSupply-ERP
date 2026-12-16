"""Paquete Inventario: Producto, Almacén, Existencia, MovimientoInventario."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, CatalogoMixin


class Almacen(CatalogoMixin, Base):
    __tablename__ = "almacen"

    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(100))
    sede: Mapped[str] = mapped_column(String(100))
    direccion: Mapped[str | None] = mapped_column(String(200))


class Producto(CatalogoMixin, Base):
    __tablename__ = "producto"
    __table_args__ = (
        CheckConstraint("precio_venta >= 0", name="ck_producto_precio"),
        CheckConstraint("stock_minimo >= 0", name="ck_producto_stock_minimo"),
    )

    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(150), index=True)
    descripcion: Mapped[str | None] = mapped_column(Text)
    categoria: Mapped[str] = mapped_column(String(60), index=True)
    unidad: Mapped[str] = mapped_column(String(10), default="PZA")
    precio_venta: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    costo_promedio: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("0"))
    stock_minimo: Mapped[Decimal] = mapped_column(Numeric(14, 3), default=Decimal("0"))
    proveedor_id: Mapped[int | None] = mapped_column(ForeignKey("proveedor.id"), index=True)

    proveedor = relationship("Proveedor", lazy="joined")


class Existencia(Base):
    __tablename__ = "existencia"
    __table_args__ = (
        UniqueConstraint("producto_id", "almacen_id", name="uq_existencia_producto_almacen"),
        CheckConstraint("cantidad >= 0", name="ck_existencia_no_negativa"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"), index=True)
    almacen_id: Mapped[int] = mapped_column(ForeignKey("almacen.id"), index=True)
    cantidad: Mapped[Decimal] = mapped_column(Numeric(14, 3), default=Decimal("0"))
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                     onupdate=func.now())

    producto: Mapped[Producto] = relationship(lazy="joined")
    almacen: Mapped[Almacen] = relationship(lazy="joined")


class MovimientoInventario(Base):
    __tablename__ = "movimiento_inventario"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    producto_id: Mapped[int] = mapped_column(ForeignKey("producto.id"), index=True)
    almacen_id: Mapped[int] = mapped_column(ForeignKey("almacen.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(10), index=True)  # ENTRADA / SALIDA / AJUSTE
    cantidad: Mapped[Decimal] = mapped_column(Numeric(14, 3))  # con signo: + entra, - sale
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("0"))
    existencia_resultante: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    motivo: Mapped[str] = mapped_column(String(200))
    referencia_tipo: Mapped[str | None] = mapped_column(String(30))  # OrdenVenta, Recepcion, Conteo...
    referencia_id: Mapped[int | None] = mapped_column()
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))

    producto: Mapped[Producto] = relationship(lazy="joined")
    almacen: Mapped[Almacen] = relationship(lazy="joined")
