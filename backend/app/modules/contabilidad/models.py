"""Paquete Contabilidad: CuentaContable, Póliza, Pago, CuentaPorPagar, CuentaPorCobrar."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, CatalogoMixin


class CuentaContable(CatalogoMixin, Base):
    __tablename__ = "cuenta_contable"

    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    tipo: Mapped[str] = mapped_column(String(10))  # ACTIVO, PASIVO, CAPITAL, INGRESO, COSTO, GASTO
    naturaleza: Mapped[str] = mapped_column(String(10))  # DEUDORA / ACREEDORA


class Poliza(Base):
    __tablename__ = "poliza"

    id: Mapped[int] = mapped_column(primary_key=True)
    folio: Mapped[str | None] = mapped_column(String(20), unique=True)
    tipo: Mapped[str] = mapped_column(String(10), index=True)  # INGRESO / EGRESO / DIARIO
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date(), index=True)
    concepto: Mapped[str] = mapped_column(String(250))
    referencia_tipo: Mapped[str | None] = mapped_column(String(30), index=True)
    referencia_id: Mapped[int | None] = mapped_column(index=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    movimientos: Mapped[list["MovimientoPoliza"]] = relationship(cascade="all, delete-orphan", lazy="selectin",
                                                                 order_by="MovimientoPoliza.id")


class MovimientoPoliza(Base):
    __tablename__ = "movimiento_poliza"
    __table_args__ = (
        CheckConstraint("cargo >= 0 AND abono >= 0 AND (cargo > 0 OR abono > 0)", name="ck_movimiento_poliza"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    poliza_id: Mapped[int] = mapped_column(ForeignKey("poliza.id", ondelete="CASCADE"), index=True)
    cuenta_id: Mapped[int] = mapped_column(ForeignKey("cuenta_contable.id"), index=True)
    cargo: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    abono: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))

    cuenta: Mapped[CuentaContable] = relationship(lazy="joined")


class CuentaPorPagar(Base):
    __tablename__ = "cuenta_por_pagar"
    __table_args__ = (CheckConstraint("saldo >= 0 AND saldo <= monto", name="ck_cxp_saldo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    proveedor_id: Mapped[int] = mapped_column(ForeignKey("proveedor.id"), index=True)
    orden_compra_id: Mapped[int | None] = mapped_column(ForeignKey("orden_compra.id"))
    recepcion_id: Mapped[int | None] = mapped_column(ForeignKey("recepcion.id"))
    concepto: Mapped[str] = mapped_column(String(200))
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    saldo: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    vencimiento: Mapped[date] = mapped_column(Date, index=True)
    estado: Mapped[str] = mapped_column(String(12), default="PENDIENTE", index=True)  # PENDIENTE/PAGADA/CANCELADA
    aviso_enviado: Mapped[bool] = mapped_column(default=False)

    proveedor = relationship("Proveedor", lazy="joined")


class CuentaPorCobrar(Base):
    __tablename__ = "cuenta_por_cobrar"
    __table_args__ = (CheckConstraint("saldo >= 0 AND saldo <= monto", name="ck_cxc_saldo"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("cliente.id"), index=True)
    orden_venta_id: Mapped[int | None] = mapped_column(ForeignKey("orden_venta.id"))
    concepto: Mapped[str] = mapped_column(String(200))
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    saldo: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    vencimiento: Mapped[date] = mapped_column(Date, index=True)
    estado: Mapped[str] = mapped_column(String(12), default="PENDIENTE", index=True)

    cliente = relationship("Cliente", lazy="joined")


class Pago(Base):
    __tablename__ = "pago"
    __table_args__ = (
        CheckConstraint("monto > 0", name="ck_pago_monto"),
        CheckConstraint("(cuenta_por_pagar_id IS NULL) <> (cuenta_por_cobrar_id IS NULL)", name="ck_pago_destino"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tipo: Mapped[str] = mapped_column(String(6))  # PAGO (a proveedor) / COBRO (de cliente)
    cuenta_por_pagar_id: Mapped[int | None] = mapped_column(ForeignKey("cuenta_por_pagar.id"), index=True)
    cuenta_por_cobrar_id: Mapped[int | None] = mapped_column(ForeignKey("cuenta_por_cobrar.id"), index=True)
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    fecha: Mapped[date] = mapped_column(Date, server_default=func.current_date())
    metodo: Mapped[str] = mapped_column(String(20))  # TRANSFERENCIA, EFECTIVO, CHEQUE, TARJETA
    referencia: Mapped[str | None] = mapped_column(String(60))
    clave_idempotencia: Mapped[str | None] = mapped_column(String(64), unique=True)
    poliza_id: Mapped[int | None] = mapped_column(ForeignKey("poliza.id"))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
