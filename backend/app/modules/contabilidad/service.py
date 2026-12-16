"""Servicios de Contabilidad: PolizaService, CuentaService, PagoService.

Los demás módulos NO escriben en las tablas contables: llaman a este servicio
(regla de la vista de implementación, sección 7.3).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.modules.contabilidad.models import (CuentaContable, CuentaPorCobrar, CuentaPorPagar, MovimientoPoliza,
                                             Pago, Poliza)
from app.shared.audit import Accion, auditoria
from app.shared.contexto import contexto_actual
from app.shared.errores import Conflicto, ErrorCampo, ErrorValidacion, NoEncontrado
from app.shared.notifications import notificaciones
from app.shared.serializacion import entidad_a_dict


class Cuentas:
    """Catálogo mínimo de cuentas usado por las reglas contables automáticas."""
    BANCOS = "1101"
    CLIENTES = "1120"
    INVENTARIO = "1150"
    IVA_ACREDITABLE = "1180"
    PROVEEDORES = "2100"
    IVA_TRASLADADO = "2160"
    CAPITAL = "3100"
    VENTAS = "4100"
    OTROS_INGRESOS = "4200"
    COSTO_VENTAS = "5100"
    SUELDOS = "6100"
    AJUSTES_INVENTARIO = "6200"


CATALOGO_CUENTAS = [
    (Cuentas.BANCOS, "Bancos", "ACTIVO", "DEUDORA"),
    (Cuentas.CLIENTES, "Clientes", "ACTIVO", "DEUDORA"),
    (Cuentas.INVENTARIO, "Inventario de mercancías", "ACTIVO", "DEUDORA"),
    (Cuentas.IVA_ACREDITABLE, "IVA acreditable", "ACTIVO", "DEUDORA"),
    (Cuentas.PROVEEDORES, "Proveedores", "PASIVO", "ACREEDORA"),
    (Cuentas.IVA_TRASLADADO, "IVA trasladado", "PASIVO", "ACREEDORA"),
    (Cuentas.CAPITAL, "Capital social", "CAPITAL", "ACREEDORA"),
    (Cuentas.VENTAS, "Ventas", "INGRESO", "ACREEDORA"),
    (Cuentas.OTROS_INGRESOS, "Otros ingresos", "INGRESO", "ACREEDORA"),
    (Cuentas.COSTO_VENTAS, "Costo de ventas", "COSTO", "DEUDORA"),
    (Cuentas.SUELDOS, "Sueldos y salarios", "GASTO", "DEUDORA"),
    (Cuentas.AJUSTES_INVENTARIO, "Mermas y ajustes de inventario", "GASTO", "DEUDORA"),
]

CENTAVO = Decimal("0.01")


def redondear(valor: Decimal) -> Decimal:
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


@dataclass
class Asiento:
    cuenta: str  # código
    cargo: Decimal = Decimal("0")
    abono: Decimal = Decimal("0")


class PolizaService:
    PREFIJOS = {"INGRESO": "I", "EGRESO": "E", "DIARIO": "D"}

    def registrar(self, db: Session, tipo: str, concepto: str, asientos: list[Asiento],
                  referencia_tipo: str | None = None, referencia_id: int | None = None,
                  fecha: date | None = None) -> Poliza:
        """Registra una póliza cuadrada (cargos = abonos). No confirma: forma parte de la transacción del llamador."""
        asientos = [Asiento(a.cuenta, redondear(a.cargo), redondear(a.abono)) for a in asientos
                    if a.cargo or a.abono]
        errores = []
        if tipo not in self.PREFIJOS:
            errores.append(ErrorCampo("tipo", "TIPO_INVALIDO", "Tipos: INGRESO, EGRESO, DIARIO."))
        if len(asientos) < 2:
            errores.append(ErrorCampo("movimientos", "POLIZA_INCOMPLETA", "Se requieren al menos dos movimientos."))
        if any(a.cargo < 0 or a.abono < 0 or (a.cargo and a.abono) for a in asientos):
            errores.append(ErrorCampo("movimientos", "MOVIMIENTO_INVALIDO",
                                      "Cada movimiento lleva cargo o abono, positivo."))
        cargos = sum((a.cargo for a in asientos), Decimal("0"))
        abonos = sum((a.abono for a in asientos), Decimal("0"))
        if cargos != abonos:
            errores.append(ErrorCampo("movimientos", "POLIZA_DESCUADRADA",
                                      f"Los cargos ({cargos}) no son iguales a los abonos ({abonos})."))
        codigos = {a.cuenta for a in asientos}
        cuentas = {c.codigo: c for c in db.scalars(select(CuentaContable).where(
            CuentaContable.codigo.in_(codigos), CuentaContable.activo.is_(True)))}
        for faltante in codigos - cuentas.keys():
            errores.append(ErrorCampo("movimientos", "CUENTA_INEXISTENTE", f"La cuenta {faltante} no existe."))
        if errores:
            raise ErrorValidacion("La póliza no es válida", errores)

        poliza = Poliza(tipo=tipo, concepto=concepto[:250], referencia_tipo=referencia_tipo,
                        referencia_id=referencia_id, usuario_id=contexto_actual().usuario_id, total=cargos)
        if fecha:
            poliza.fecha = fecha
        poliza.movimientos = [MovimientoPoliza(cuenta_id=cuentas[a.cuenta].id, cargo=a.cargo, abono=a.abono)
                              for a in asientos]
        db.add(poliza)
        db.flush()
        poliza.folio = f"{self.PREFIJOS[tipo]}-{poliza.id:06d}"
        auditoria.registrar(db, Accion.CREAR, "Poliza", poliza.id, None,
                            {"folio": poliza.folio, "concepto": poliza.concepto, "total": str(cargos)})
        return poliza

    def revertir(self, db: Session, referencia_tipo: str, referencia_id: int, concepto: str) -> list[Poliza]:
        """Genera pólizas inversas de las registradas para una operación (p. ej. venta cancelada)."""
        originales = list(db.scalars(select(Poliza).where(Poliza.referencia_tipo == referencia_tipo,
                                                          Poliza.referencia_id == referencia_id)))
        inversas = []
        for p in originales:
            asientos = [Asiento(m.cuenta.codigo, cargo=m.abono, abono=m.cargo) for m in p.movimientos]
            inversas.append(self.registrar(db, "DIARIO", f"{concepto} (reversa de {p.folio})", asientos,
                                           f"{referencia_tipo}Cancelada", referencia_id))
        return inversas


class CuentaService:
    def crear_cxp(self, db: Session, proveedor_id: int, monto: Decimal, dias_credito: int, concepto: str,
                  orden_compra_id: int | None = None, recepcion_id: int | None = None) -> CuentaPorPagar:
        cxp = CuentaPorPagar(proveedor_id=proveedor_id, orden_compra_id=orden_compra_id, recepcion_id=recepcion_id,
                             concepto=concepto[:200], monto=redondear(monto), saldo=redondear(monto),
                             vencimiento=date.today() + timedelta(days=dias_credito))
        db.add(cxp)
        db.flush()
        return cxp

    def crear_cxc(self, db: Session, cliente_id: int, monto: Decimal, dias_credito: int, concepto: str,
                  orden_venta_id: int | None = None) -> CuentaPorCobrar:
        cxc = CuentaPorCobrar(cliente_id=cliente_id, orden_venta_id=orden_venta_id, concepto=concepto[:200],
                              monto=redondear(monto), saldo=redondear(monto),
                              vencimiento=date.today() + timedelta(days=dias_credito))
        db.add(cxc)
        db.flush()
        return cxc

    def saldo_cliente(self, db: Session, cliente_id: int) -> Decimal:
        return db.scalar(select(func.coalesce(func.sum(CuentaPorCobrar.saldo), 0)).where(
            CuentaPorCobrar.cliente_id == cliente_id, CuentaPorCobrar.estado == "PENDIENTE")) or Decimal("0")

    def cancelar_cxc_de_venta(self, db: Session, orden_venta_id: int) -> None:
        for cxc in db.scalars(select(CuentaPorCobrar).where(CuentaPorCobrar.orden_venta_id == orden_venta_id)
                              .with_for_update(of=CuentaPorCobrar)):
            if cxc.saldo != cxc.monto:
                raise Conflicto("La venta tiene cobros registrados; no se puede cancelar.")
            cxc.estado, cxc.saldo = "CANCELADA", Decimal("0")

    def avisar_vencimientos(self, db: Session) -> int:
        """Pago próximo a vencer → Contador (evento de Notificaciones)."""
        limite = date.today() + timedelta(days=settings.dias_aviso_vencimiento)
        cuentas = list(db.scalars(select(CuentaPorPagar).where(
            CuentaPorPagar.estado == "PENDIENTE", CuentaPorPagar.aviso_enviado.is_(False),
            CuentaPorPagar.vencimiento <= limite).with_for_update(skip_locked=True, of=CuentaPorPagar)))
        for cxp in cuentas:
            notificaciones.notificar(db, "pago_por_vencer", ["rol:Contador"], {
                "proveedor": cxp.proveedor.razon_social, "monto": f"{cxp.saldo:,.2f}",
                "vencimiento": cxp.vencimiento.strftime("%d/%m/%Y"), "enlace": "/contabilidad/cxp"})
            cxp.aviso_enviado = True
        db.commit()
        return len(cuentas)


class PagoService:
    METODOS = {"TRANSFERENCIA", "EFECTIVO", "CHEQUE", "TARJETA"}

    def registrar(self, db: Session, tipo: str, cuenta_id: int, monto: Decimal, metodo: str,
                  referencia: str | None = None, clave_idempotencia: str | None = None) -> tuple[Pago, bool]:
        """Registra un pago a proveedor (PAGO) o un cobro a cliente (COBRO).

        Idempotente: si llega la misma clave dos veces (doble clic o reintento), devuelve
        el pago original. Devuelve (pago, creado).
        """
        if clave_idempotencia:
            existente = db.scalar(select(Pago).where(Pago.clave_idempotencia == clave_idempotencia))
            if existente:
                return existente, False
        errores = []
        if tipo not in ("PAGO", "COBRO"):
            errores.append(ErrorCampo("tipo", "TIPO_INVALIDO", "Use PAGO o COBRO."))
        if metodo not in self.METODOS:
            errores.append(ErrorCampo("metodo", "METODO_INVALIDO", f"Métodos: {', '.join(sorted(self.METODOS))}."))
        monto = redondear(Decimal(monto))
        if monto <= 0:
            errores.append(ErrorCampo("monto", "RANGO_MINIMO", "El monto debe ser mayor que cero."))
        if errores:
            raise ErrorValidacion(errores=errores)

        modelo = CuentaPorPagar if tipo == "PAGO" else CuentaPorCobrar
        cuenta = db.scalar(select(modelo).where(modelo.id == cuenta_id).with_for_update(of=modelo))
        if cuenta is None:
            raise NoEncontrado("La cuenta no existe")
        if cuenta.estado != "PENDIENTE":
            raise Conflicto(f"La cuenta está {cuenta.estado.lower()}")
        if monto > cuenta.saldo:
            raise ErrorValidacion(errores=[ErrorCampo("monto", "MONTO_EXCEDE_SALDO",
                                                      f"El monto excede el saldo pendiente ({cuenta.saldo}).")])
        anterior = entidad_a_dict(cuenta)
        cuenta.saldo -= monto
        if cuenta.saldo == 0:
            cuenta.estado = "PAGADA"
        if tipo == "PAGO":
            poliza = polizas.registrar(db, "EGRESO", f"Pago a proveedor — {cuenta.concepto}",
                                       [Asiento(Cuentas.PROVEEDORES, cargo=monto), Asiento(Cuentas.BANCOS, abono=monto)],
                                       "Pago", None)
        else:
            poliza = polizas.registrar(db, "INGRESO", f"Cobro a cliente — {cuenta.concepto}",
                                       [Asiento(Cuentas.BANCOS, cargo=monto), Asiento(Cuentas.CLIENTES, abono=monto)],
                                       "Pago", None)
        pago = Pago(tipo=tipo, monto=monto, metodo=metodo, referencia=referencia,
                    clave_idempotencia=clave_idempotencia, poliza_id=poliza.id,
                    usuario_id=contexto_actual().usuario_id,
                    cuenta_por_pagar_id=cuenta.id if tipo == "PAGO" else None,
                    cuenta_por_cobrar_id=cuenta.id if tipo == "COBRO" else None)
        db.add(pago)
        try:
            db.flush()
        except IntegrityError:  # misma clave enviada en paralelo
            db.rollback()
            existente = db.scalar(select(Pago).where(Pago.clave_idempotencia == clave_idempotencia))
            if existente:
                return existente, False
            raise
        poliza.referencia_id = pago.id
        auditoria.registrar(db, Accion.ACTUALIZAR, modelo.__name__, cuenta.id, anterior, entidad_a_dict(cuenta))
        auditoria.registrar(db, Accion.CREAR, "Pago", pago.id, None, entidad_a_dict(pago))
        db.commit()
        return pago, True


polizas = PolizaService()
cuentas = CuentaService()
pagos = PagoService()
