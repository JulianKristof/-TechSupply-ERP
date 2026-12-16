"""Servicios de Compras: ProveedorService, RequisicionService, OrdenCompraService, RecepcionService."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.modules.compras.models import (DetalleOC, DetalleRecepcion, EstadoOC, OrdenCompra, Proveedor, Recepcion,
                                        Requisicion)
from app.modules.contabilidad.service import Asiento, Cuentas, cuentas, polizas, redondear
from app.modules.inventario.models import Almacen, Producto
from app.modules.inventario.service import existencias
from app.shared.audit import Accion, auditoria
from app.shared.contexto import contexto_actual
from app.shared.crud import CrudService
from app.shared.errores import Conflicto, ErrorCampo, ErrorValidacion, NoEncontrado
from app.shared.notifications import notificaciones
from app.shared.search import SearchService
from app.shared.serializacion import entidad_a_dict
from app.shared.validation import (CantidadPositiva, ContextoValidacion, Correo, Longitud, Obligatorio, ParaCada,
                                   Rango, ReglaFuncion, Rfc, Unico, Validador)


class ProveedorService(CrudService):
    modelo = Proveedor
    recurso = "compras"
    validador = Validador(
        Obligatorio("rfc", "razon_social"), Rfc("rfc"),
        Unico(Proveedor, "rfc", "RFC_DUPLICADO", "Ya existe un proveedor con este RFC."),
        Longitud("razon_social", 3, 150), Correo("correo"), Rango("dias_credito", 0, 365),
    )
    busqueda = SearchService.para_modelo(Proveedor, ["id", "rfc", "razon_social", "contacto", "dias_credito",
                                                     "activo"], campos_texto=["rfc", "razon_social", "contacto"],
                                         orden_defecto="razon_social")

    def antes_de_guardar(self, db, datos, entidad):
        if datos.get("rfc"):
            datos["rfc"] = datos["rfc"].strip().upper()
        return datos


proveedores = ProveedorService()


def _existe_activo(modelo, campo: str, etiqueta: str):
    def regla(obj, ctx: ContextoValidacion):
        valor = obj.get(campo)
        if valor is not None:
            e = ctx.db.get(modelo, valor)
            if e is None or not e.activo:
                return [(campo, "NO_EXISTE", f"{etiqueta} no existe o está inactivo.")]
    return ReglaFuncion(regla)


VALIDADOR_LINEA_OC = Validador(Obligatorio("producto_id", "cantidad", "costo_unitario"),
                               CantidadPositiva("cantidad"), Rango("costo_unitario", minimo=Decimal("0")),
                               _existe_activo(Producto, "producto_id", "El producto"))
VALIDADOR_OC = Validador(Obligatorio("proveedor_id", "almacen_id"),
                         _existe_activo(Proveedor, "proveedor_id", "El proveedor"),
                         _existe_activo(Almacen, "almacen_id", "El almacén"),
                         ParaCada("detalles", VALIDADOR_LINEA_OC))

BUSQUEDA_OC = SearchService.para_modelo(OrdenCompra, ["id", "folio", "proveedor_id", "almacen_id", "estado", "fecha",
                                                      "total"], campos_texto=["folio"], orden_defecto="-id",
                                        proveedor=Proveedor.razon_social)
BUSQUEDA_REQ = SearchService.para_modelo(Requisicion, ["id", "folio", "estado", "producto_id", "solicitante_id",
                                                       "creado_en"], orden_defecto="-id")
BUSQUEDA_RECEPCION = SearchService.para_modelo(Recepcion, ["id", "folio", "orden_id", "almacen_id", "fecha"],
                                               orden_defecto="-id")


class OrdenCompraService:
    def obtener(self, db: Session, orden_id: int, bloquear: bool = False) -> OrdenCompra:
        consulta = select(OrdenCompra).where(OrdenCompra.id == orden_id)
        if bloquear:
            consulta = consulta.with_for_update(of=OrdenCompra)
        orden = db.scalar(consulta)
        if orden is None:
            raise NoEncontrado("La orden de compra no existe")
        return orden

    def crear(self, db: Session, datos: dict, requisiciones: list[int] | None = None) -> OrdenCompra:
        VALIDADOR_OC.validar(datos, ContextoValidacion(db=db)).lanzar_si_invalido()
        orden = OrdenCompra(proveedor_id=datos["proveedor_id"], almacen_id=datos["almacen_id"],
                            fecha_entrega_estimada=datos.get("fecha_entrega_estimada"), notas=datos.get("notas"),
                            creado_por=contexto_actual().usuario_id)
        subtotal = Decimal("0")
        for linea in datos["detalles"]:
            importe = redondear(Decimal(linea["cantidad"]) * Decimal(linea["costo_unitario"]))
            subtotal += importe
            orden.detalles.append(DetalleOC(producto_id=linea["producto_id"], cantidad=linea["cantidad"],
                                            costo_unitario=linea["costo_unitario"], importe=importe))
        orden.subtotal = subtotal
        orden.impuestos = redondear(subtotal * settings.iva_tasa)
        orden.total = orden.subtotal + orden.impuestos
        db.add(orden)
        db.flush()
        orden.folio = f"OC-{orden.id:06d}"
        for req_id in requisiciones or []:
            req = db.get(Requisicion, req_id)
            if req is None or req.estado != "APROBADA":
                raise ErrorValidacion(errores=[ErrorCampo("requisiciones", "REQUISICION_INVALIDA",
                                                          f"La requisición {req_id} no está aprobada.")])
            req.estado, req.orden_compra_id = "ORDENADA", orden.id
        auditoria.registrar(db, Accion.CREAR, "OrdenCompra", orden.id, None, entidad_a_dict(orden))
        db.commit()
        return orden

    def aprobar(self, db: Session, orden_id: int) -> OrdenCompra:
        orden = self.obtener(db, orden_id, bloquear=True)
        if orden.estado != EstadoOC.BORRADOR:
            raise Conflicto(f"Solo se aprueban órdenes en borrador (estado actual: {orden.estado}).")
        anterior = entidad_a_dict(orden)
        orden.estado, orden.aprobado_por, orden.version = EstadoOC.APROBADA, contexto_actual().usuario_id, orden.version + 1
        auditoria.registrar(db, Accion.ACTUALIZAR, "OrdenCompra", orden.id, anterior, entidad_a_dict(orden))
        notificaciones.notificar(db, "orden_compra_aprobada", ["rol:Compras", "rol:Almacen"], {
            "folio": orden.folio, "proveedor": orden.proveedor.razon_social, "total": f"{orden.total:,.2f}",
            "enlace": f"/compras/ordenes/{orden.id}"})
        db.commit()
        return orden

    def cancelar(self, db: Session, orden_id: int, motivo: str) -> OrdenCompra:
        orden = self.obtener(db, orden_id, bloquear=True)
        if orden.estado not in (EstadoOC.BORRADOR, EstadoOC.APROBADA):
            raise Conflicto("Solo se cancelan órdenes sin recepciones.")
        anterior = entidad_a_dict(orden)
        orden.estado, orden.version = EstadoOC.CANCELADA, orden.version + 1
        orden.notas = f"{orden.notas or ''}\nCancelada: {motivo}".strip()
        auditoria.registrar(db, Accion.ACTUALIZAR, "OrdenCompra", orden.id, anterior, entidad_a_dict(orden))
        db.commit()
        return orden

    def historial_precios(self, db: Session, producto_id: int) -> list[dict]:
        filas = db.execute(
            select(OrdenCompra.folio, OrdenCompra.fecha, Proveedor.razon_social, DetalleOC.cantidad,
                   DetalleOC.costo_unitario)
            .join(DetalleOC, DetalleOC.orden_id == OrdenCompra.id).join(Proveedor)
            .where(DetalleOC.producto_id == producto_id, OrdenCompra.estado != EstadoOC.CANCELADA)
            .order_by(OrdenCompra.fecha.desc(), OrdenCompra.id.desc()).limit(50)).all()
        return [{"folio": f, "fecha": fe, "proveedor": p, "cantidad": c, "costo_unitario": cu}
                for f, fe, p, c, cu in filas]


class RecepcionService:
    def recibir(self, db: Session, orden_id: int, lineas: list[dict], notas: str | None = None) -> Recepcion:
        """Escenario 2: recibir mercancía de una orden de compra (todo en una transacción)."""
        orden = ordenes_compra.obtener(db, orden_id, bloquear=True)
        if orden.estado not in (EstadoOC.APROBADA, EstadoOC.RECIBIDA_PARCIAL):
            raise Conflicto(f"La orden {orden.folio} no está pendiente de recibir (estado: {orden.estado}).")
        detalles = {d.id: d for d in orden.detalles}
        errores: list[ErrorCampo] = []
        if not lineas:
            errores.append(ErrorCampo("lineas", "LISTA_VACIA", "Indique al menos un producto recibido."))
        vistos = set()
        for i, l in enumerate(lineas):
            d = detalles.get(l.get("detalle_oc_id"))
            cantidad = Decimal(str(l.get("cantidad") or 0))
            if d is None:
                errores.append(ErrorCampo(f"lineas[{i}].detalle_oc_id", "NO_PERTENECE",
                                          "La línea no pertenece a la orden."))
                continue
            if d.id in vistos:
                errores.append(ErrorCampo(f"lineas[{i}].detalle_oc_id", "DUPLICADO", "Línea repetida."))
            vistos.add(d.id)
            if cantidad <= 0:
                errores.append(ErrorCampo(f"lineas[{i}].cantidad", "RANGO_MINIMO", "La cantidad debe ser mayor que cero."))
            elif cantidad > d.pendiente:  # regla: recibido ≤ ordenado
                errores.append(ErrorCampo(f"lineas[{i}].cantidad", "EXCEDE_ORDENADO",
                                          f"{d.producto.sku}: se ordenaron {d.cantidad.normalize():f} y quedan "
                                          f"{d.pendiente.normalize():f} por recibir."))
        if errores:
            raise ErrorValidacion("La recepción no es válida", errores)

        recepcion = Recepcion(orden_id=orden.id, almacen_id=orden.almacen_id, notas=notas,
                              usuario_id=contexto_actual().usuario_id)
        db.add(recepcion)
        db.flush()
        recepcion.folio = f"RC-{recepcion.id:06d}"
        bloqueadas = existencias.bloquear(db, [(detalles[l["detalle_oc_id"]].producto_id, orden.almacen_id)
                                               for l in lineas])
        subtotal = Decimal("0")
        for l in lineas:
            d = detalles[l["detalle_oc_id"]]
            cantidad = Decimal(str(l["cantidad"]))
            existencias.registrar_movimiento(db, bloqueadas[(d.producto_id, orden.almacen_id)], "ENTRADA", cantidad,
                                             f"Recepción {recepcion.folio} de {orden.folio}", "Recepcion",
                                             recepcion.id, costo_unitario=d.costo_unitario)
            d.cantidad_recibida += cantidad
            subtotal += redondear(cantidad * d.costo_unitario)
            recepcion.detalles.append(DetalleRecepcion(detalle_oc_id=d.id, producto_id=d.producto_id,
                                                       cantidad=cantidad, costo_unitario=d.costo_unitario))
        iva = redondear(subtotal * settings.iva_tasa)
        total = subtotal + iva
        recepcion.total = total

        # Contabilidad: cuenta por pagar y póliza (inventario + IVA acreditable contra proveedores).
        cuentas.crear_cxp(db, orden.proveedor_id, total, orden.proveedor.dias_credito,
                          f"{orden.folio} / {recepcion.folio} — {orden.proveedor.razon_social}",
                          orden_compra_id=orden.id, recepcion_id=recepcion.id)
        polizas.registrar(db, "DIARIO", f"Compra {orden.folio} recepción {recepcion.folio}", [
            Asiento(Cuentas.INVENTARIO, cargo=subtotal), Asiento(Cuentas.IVA_ACREDITABLE, cargo=iva),
            Asiento(Cuentas.PROVEEDORES, abono=total)], "Recepcion", recepcion.id)

        anterior_estado = orden.estado
        orden.estado = (EstadoOC.RECIBIDA if all(d.pendiente == 0 for d in orden.detalles)
                        else EstadoOC.RECIBIDA_PARCIAL)
        orden.version += 1
        auditoria.registrar(db, Accion.OPERACION, "Recepcion", recepcion.id, {"estado_orden": anterior_estado},
                            {"folio": recepcion.folio, "orden": orden.folio, "estado_orden": orden.estado,
                             "total": str(total),
                             "lineas": [{"detalle_oc_id": l["detalle_oc_id"], "cantidad": str(l["cantidad"])}
                                        for l in lineas]})
        notificaciones.notificar(db, "orden_compra_recibida", ["rol:Compras"], {
            "folio": orden.folio, "estado": "recibida" if orden.estado == EstadoOC.RECIBIDA else "recibida parcial",
            "recepcion": recepcion.folio, "enlace": f"/compras/ordenes/{orden.id}"})
        db.commit()
        return recepcion


class RequisicionService:
    def crear(self, db: Session, producto_id: int, cantidad: Decimal, justificacion: str) -> Requisicion:
        Validador(Obligatorio("justificacion"), CantidadPositiva("cantidad"),
                  _existe_activo(Producto, "producto_id", "El producto")).validar(
            {"producto_id": producto_id, "cantidad": cantidad, "justificacion": justificacion},
            ContextoValidacion(db=db)).lanzar_si_invalido()
        req = Requisicion(solicitante_id=contexto_actual().usuario_id, producto_id=producto_id, cantidad=cantidad,
                          justificacion=justificacion)
        db.add(req)
        db.flush()
        req.folio = f"RQ-{req.id:06d}"
        auditoria.registrar(db, Accion.CREAR, "Requisicion", req.id, None, entidad_a_dict(req))
        notificaciones.notificar(db, "requisicion_creada", ["rol:Compras"], {
            "folio": req.folio, "producto": req.producto.nombre if req.producto else "",
            "cantidad": f"{Decimal(cantidad).normalize():f}", "enlace": "/compras/requisiciones"})
        db.commit()
        return req

    def resolver(self, db: Session, req_id: int, aprobar: bool) -> Requisicion:
        req = db.scalar(select(Requisicion).where(Requisicion.id == req_id).with_for_update(of=Requisicion))
        if req is None:
            raise NoEncontrado("La requisición no existe")
        if req.estado != "PENDIENTE":
            raise Conflicto("La requisición ya fue resuelta.")
        anterior = entidad_a_dict(req)
        req.estado = "APROBADA" if aprobar else "RECHAZADA"
        req.resuelto_por = contexto_actual().usuario_id
        auditoria.registrar(db, Accion.ACTUALIZAR, "Requisicion", req.id, anterior, entidad_a_dict(req))
        notificaciones.notificar(db, "requisicion_resuelta", [req.solicitante_id], {
            "folio": req.folio, "estado": req.estado.lower(), "enlace": "/compras/requisiciones"})
        db.commit()
        return req


ordenes_compra = OrdenCompraService()
recepciones = RecepcionService()
requisiciones = RequisicionService()
