"""Servicios de Ventas: ClienteService, OrdenVentaService, FacturaService."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.modules.contabilidad.service import Asiento, Cuentas, cuentas, polizas, redondear
from app.modules.inventario.models import Almacen, Producto
from app.modules.inventario.service import existencias
from app.modules.ventas.models import Cliente, DetalleOV, EstadoOV, Factura, OrdenVenta
from app.shared.audit import Accion, auditoria
from app.shared.contexto import contexto_actual
from app.shared.crud import CrudService
from app.shared.errores import Conflicto, ErrorCampo, ErrorValidacion, NoEncontrado
from app.shared.notifications import notificaciones
from app.shared.search import SearchService
from app.shared.serializacion import entidad_a_dict
from app.shared.validation import (CantidadPositiva, ContextoValidacion, Correo, Longitud, Obligatorio, ParaCada,
                                   Rango, ReglaFuncion, Rfc, Validador)


class ClienteService(CrudService):
    modelo = Cliente
    recurso = "ventas"
    validador = Validador(Obligatorio("rfc", "nombre"), Rfc("rfc"), Longitud("nombre", 3, 150), Correo("correo"),
                          Rango("limite_credito", minimo=Decimal("0")), Rango("dias_credito", 0, 180))
    busqueda = SearchService.para_modelo(Cliente, ["id", "rfc", "nombre", "correo", "limite_credito", "dias_credito",
                                                   "activo"], campos_texto=["rfc", "nombre", "correo"],
                                         orden_defecto="nombre")

    def antes_de_guardar(self, db, datos, entidad):
        if datos.get("rfc"):
            datos["rfc"] = datos["rfc"].strip().upper()
        return datos


clientes = ClienteService()


# ------------------------------------------------------------------ cálculo de importes (RF-10)
@dataclass
class LineaCalculada:
    producto: Producto
    cantidad: Decimal
    precio_unitario: Decimal
    descuento_pct: Decimal
    descuento_importe: Decimal
    importe: Decimal


@dataclass
class Calculo:
    lineas: list[LineaCalculada] = field(default_factory=list)
    subtotal: Decimal = Decimal("0")
    descuento: Decimal = Decimal("0")
    impuestos: Decimal = Decimal("0")
    total: Decimal = Decimal("0")

    def a_dict(self) -> dict:
        return {
            "lineas": [{"producto_id": l.producto.id, "sku": l.producto.sku, "producto": l.producto.nombre,
                        "cantidad": l.cantidad, "precio_unitario": l.precio_unitario,
                        "descuento_pct": l.descuento_pct, "descuento_importe": l.descuento_importe,
                        "importe": l.importe} for l in self.lineas],
            "subtotal": self.subtotal, "descuento": self.descuento, "impuestos": self.impuestos,
            "total": self.total, "iva_tasa": settings.iva_tasa,
        }


def _producto_activo(obj, ctx: ContextoValidacion):
    p = ctx.db.get(Producto, obj.get("producto_id")) if obj.get("producto_id") else None
    if p is None or not p.activo:
        return [("producto_id", "NO_EXISTE", "El producto no existe o está inactivo.")]


def _cliente_y_almacen(obj, ctx: ContextoValidacion):
    errores = []
    c = ctx.db.get(Cliente, obj.get("cliente_id")) if obj.get("cliente_id") else None
    if c is None or not c.activo:
        errores.append(("cliente_id", "NO_EXISTE", "El cliente no existe o está inactivo."))
    a = ctx.db.get(Almacen, obj.get("almacen_id")) if obj.get("almacen_id") else None
    if a is None or not a.activo:
        errores.append(("almacen_id", "NO_EXISTE", "El almacén no existe o está inactivo."))
    return errores


def validador_venta() -> Validador:
    linea = Validador(Obligatorio("producto_id", "cantidad"), CantidadPositiva("cantidad"),
                      Rango("descuento_pct", Decimal("0"), settings.descuento_maximo,
                            mensaje=f"El descuento debe estar entre 0 y {settings.descuento_maximo * 100:.0f} %."),
                      ReglaFuncion(_producto_activo))
    return Validador(Obligatorio("cliente_id", "almacen_id"), ReglaFuncion(_cliente_y_almacen),
                     ParaCada("lineas", linea))


class OrdenVentaService:
    def calcular(self, db: Session, lineas: list[dict]) -> Calculo:
        calc = Calculo()
        for l in lineas:
            p = db.get(Producto, l["producto_id"])
            cantidad = Decimal(str(l["cantidad"]))
            pct = Decimal(str(l.get("descuento_pct") or 0))
            bruto = redondear(cantidad * p.precio_venta)
            desc = redondear(bruto * pct)
            calc.lineas.append(LineaCalculada(p, cantidad, p.precio_venta, pct, desc, bruto - desc))
            calc.subtotal += bruto
            calc.descuento += desc
        base = calc.subtotal - calc.descuento
        calc.impuestos = redondear(base * settings.iva_tasa)
        calc.total = base + calc.impuestos
        return calc

    def cotizar(self, db: Session, datos: dict) -> Calculo:
        validador_venta().validar(datos, ContextoValidacion(db=db)).lanzar_si_invalido()
        return self.calcular(db, datos["lineas"])

    def obtener(self, db: Session, orden_id: int, bloquear: bool = False) -> OrdenVenta:
        consulta = select(OrdenVenta).where(OrdenVenta.id == orden_id)
        if bloquear:
            consulta = consulta.with_for_update(of=OrdenVenta)
        orden = db.scalar(consulta)
        if orden is None:
            raise NoEncontrado("El pedido no existe")
        return orden

    def registrar(self, db: Session, datos: dict, clave_idempotencia: str | None = None) -> tuple[OrdenVenta, bool]:
        """Escenario 1: registrar una venta. Devuelve (orden, creada)."""
        # Idempotencia: un doble clic o un reintento con la misma clave no duplica la venta.
        if clave_idempotencia:
            previa = db.scalar(select(OrdenVenta).where(OrdenVenta.clave_idempotencia == clave_idempotencia))
            if previa:
                return previa, False

        validador_venta().validar(datos, ContextoValidacion(db=db)).lanzar_si_invalido()
        cliente = db.get(Cliente, datos["cliente_id"])
        almacen_id = datos["almacen_id"]
        calc = self.calcular(db, datos["lineas"])

        # Crédito disponible del cliente (regla de negocio 9.8)
        if cliente.dias_credito > 0:
            saldo = cuentas.saldo_cliente(db, cliente.id)
            disponible = cliente.limite_credito - saldo
            if calc.total > disponible:
                raise ErrorValidacion("Crédito insuficiente", [ErrorCampo(
                    "cliente_id", "CREDITO_INSUFICIENTE",
                    f"El total ({calc.total:,.2f}) supera el crédito disponible ({disponible:,.2f}).")])

        # Transacción: bloqueo de existencias (SELECT … FOR UPDATE) en orden de producto.
        requerido: dict[int, Decimal] = defaultdict(Decimal)
        for l in calc.lineas:
            requerido[l.producto.id] += l.cantidad
        bloqueadas = existencias.bloquear(db, [(pid, almacen_id) for pid in requerido])
        errores = []
        for pid, cantidad in requerido.items():
            e = bloqueadas[(pid, almacen_id)]
            if e.cantidad < cantidad:
                errores.append(ErrorCampo(
                    f"lineas[{next(i for i, l in enumerate(calc.lineas) if l.producto.id == pid)}].cantidad",
                    "EXISTENCIA_INSUFICIENTE",
                    f"{e.producto.sku}: disponible {e.cantidad.normalize():f}, solicitado {cantidad.normalize():f}."))
        if errores:
            db.rollback()  # libera los bloqueos
            raise ErrorValidacion("Existencia insuficiente", errores)

        orden = OrdenVenta(cliente_id=cliente.id, almacen_id=almacen_id, vendedor_id=contexto_actual().usuario_id,
                           subtotal=calc.subtotal, descuento=calc.descuento, impuestos=calc.impuestos,
                           total=calc.total, costo_total=Decimal("0"), notas=datos.get("notas"),
                           clave_idempotencia=clave_idempotencia)
        costo_total = Decimal("0")
        for l in calc.lineas:
            costo = l.producto.costo_promedio
            costo_total += redondear(l.cantidad * costo)
            orden.detalles.append(DetalleOV(producto_id=l.producto.id, cantidad=l.cantidad,
                                            precio_unitario=l.precio_unitario, descuento_pct=l.descuento_pct,
                                            descuento_importe=l.descuento_importe, importe=l.importe,
                                            costo_unitario=costo))
        orden.costo_total = costo_total
        db.add(orden)
        try:
            db.flush()
        except IntegrityError:  # otra solicitud con la misma clave ganó la carrera
            db.rollback()
            previa = db.scalar(select(OrdenVenta).where(OrdenVenta.clave_idempotencia == clave_idempotencia))
            if previa:
                return previa, False
            raise
        orden.folio = f"OV-{orden.id:06d}"

        for l in calc.lineas:
            existencias.registrar_movimiento(db, bloqueadas[(l.producto.id, almacen_id)], "SALIDA", -l.cantidad,
                                             f"Venta {orden.folio}", "OrdenVenta", orden.id)

        base = calc.subtotal - calc.descuento
        cuentas.crear_cxc(db, cliente.id, calc.total, cliente.dias_credito, f"{orden.folio} — {cliente.nombre}",
                          orden_venta_id=orden.id)
        polizas.registrar(db, "DIARIO", f"Venta {orden.folio} a {cliente.nombre}", [
            Asiento(Cuentas.CLIENTES, cargo=calc.total), Asiento(Cuentas.VENTAS, abono=base),
            Asiento(Cuentas.IVA_TRASLADADO, abono=calc.impuestos)], "OrdenVenta", orden.id)
        if costo_total > 0:
            polizas.registrar(db, "DIARIO", f"Costo de venta {orden.folio}", [
                Asiento(Cuentas.COSTO_VENTAS, cargo=costo_total), Asiento(Cuentas.INVENTARIO, abono=costo_total)],
                "OrdenVenta", orden.id)
        auditoria.registrar(db, Accion.CREAR, "OrdenVenta", orden.id, None, {
            **entidad_a_dict(orden),
            "lineas": [{"sku": l.producto.sku, "cantidad": str(l.cantidad), "importe": str(l.importe)}
                       for l in calc.lineas]})
        if orden.vendedor_id:
            notificaciones.notificar(db, "pedido_confirmado", [orden.vendedor_id], {
                "folio": orden.folio, "cliente": cliente.nombre, "total": f"{calc.total:,.2f}",
                "enlace": f"/ventas/pedidos/{orden.id}"}, canales=["app"])
        db.commit()
        return orden, True

    def cancelar(self, db: Session, orden_id: int, motivo: str) -> OrdenVenta:
        orden = self.obtener(db, orden_id, bloquear=True)
        if orden.estado == EstadoOV.CANCELADA:
            raise Conflicto("El pedido ya está cancelado.")
        anterior = entidad_a_dict(orden)
        cuentas.cancelar_cxc_de_venta(db, orden.id)
        bloqueadas = existencias.bloquear(db, [(d.producto_id, orden.almacen_id) for d in orden.detalles])
        for d in orden.detalles:
            existencias.registrar_movimiento(db, bloqueadas[(d.producto_id, orden.almacen_id)], "ENTRADA", d.cantidad,
                                             f"Cancelación {orden.folio}", "OrdenVenta", orden.id)
        polizas.revertir(db, "OrdenVenta", orden.id, f"Cancelación {orden.folio}")
        factura = db.scalar(select(Factura).where(Factura.orden_venta_id == orden.id))
        if factura:
            factura.estado = "CANCELADA"
        orden.estado = EstadoOV.CANCELADA
        orden.notas = f"{orden.notas or ''}\nCancelado: {motivo}".strip()
        auditoria.registrar(db, Accion.ACTUALIZAR, "OrdenVenta", orden.id, anterior, entidad_a_dict(orden))
        db.commit()
        return orden

    def facturar(self, db: Session, orden_id: int) -> Factura:
        orden = self.obtener(db, orden_id, bloquear=True)
        if orden.estado != EstadoOV.CONFIRMADA:
            raise Conflicto(f"Solo se facturan pedidos confirmados (estado: {orden.estado}).")
        base = orden.subtotal - orden.descuento
        factura = Factura(orden_venta_id=orden.id, cliente_id=orden.cliente_id, subtotal=base,
                          impuestos=orden.impuestos, total=orden.total)
        db.add(factura)
        db.flush()
        factura.folio = f"F-{factura.id:06d}"
        orden.estado = EstadoOV.FACTURADA
        auditoria.registrar(db, Accion.CREAR, "Factura", factura.id, None, entidad_a_dict(factura))
        db.commit()
        return factura


ordenes_venta = OrdenVentaService()

BUSQUEDA_OV = SearchService.para_modelo(OrdenVenta, ["id", "folio", "cliente_id", "almacen_id", "vendedor_id",
                                                     "estado", "fecha", "total"], campos_texto=["folio"],
                                        orden_defecto="-id", cliente=Cliente.nombre)
BUSQUEDA_FACTURAS = SearchService.para_modelo(Factura, ["id", "folio", "cliente_id", "fecha", "estado", "total"],
                                              campos_texto=["folio"], orden_defecto="-id")
