"""Controladores de Compras: ProveedorController, OrdenCompraController, RecepcionController."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.modules.compras.models import OrdenCompra, Proveedor, Recepcion, Requisicion
from app.modules.compras.service import (BUSQUEDA_OC, BUSQUEDA_RECEPCION, BUSQUEDA_REQ, ordenes_compra, proveedores,
                                         recepciones, requisiciones)
from app.shared.auth.deps import requiere
from app.shared.auth.models import Usuario
from app.shared.crud import crear_router_crud
from app.shared.esquemas import Entrada, Salida, SalidaCatalogo
from app.shared.search import ParametrosBusqueda, parametros_busqueda

router = APIRouter(tags=["Compras"])


class ProveedorEntrada(Entrada):
    rfc: str = Field(max_length=13)
    razon_social: str = Field(max_length=150)
    contacto: str | None = Field(default=None, max_length=120)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)
    dias_credito: int = 30


class ProveedorSalida(SalidaCatalogo):
    rfc: str
    razon_social: str
    contacto: str | None
    correo: str | None
    telefono: str | None
    direccion: str | None
    dias_credito: int


crear_router_crud(proveedores, "/api/proveedores", ProveedorEntrada, ProveedorSalida, "Compras", router)


class LineaOCEntrada(Entrada):
    producto_id: int
    cantidad: Decimal = Field(gt=0)
    costo_unitario: Decimal = Field(ge=0)


class OrdenCompraEntrada(Entrada):
    proveedor_id: int
    almacen_id: int
    fecha_entrega_estimada: date | None = None
    notas: str | None = Field(default=None, max_length=1000)
    detalles: list[LineaOCEntrada] = Field(min_length=1)
    requisiciones: list[int] = []


class DetalleOCSalida(Salida):
    id: int
    producto_id: int
    cantidad: Decimal
    costo_unitario: Decimal
    cantidad_recibida: Decimal
    importe: Decimal
    pendiente: Decimal
    sku: str = ""
    producto: str = ""


class OrdenCompraSalida(Salida):
    id: int
    folio: str | None
    proveedor_id: int
    proveedor: str = ""
    almacen_id: int
    almacen: str = ""
    estado: str
    fecha: date
    fecha_entrega_estimada: date | None
    subtotal: Decimal
    impuestos: Decimal
    total: Decimal
    notas: str | None
    version: int
    detalles: list[DetalleOCSalida] = []

    @classmethod
    def de(cls, o: OrdenCompra, con_detalles: bool = True) -> "OrdenCompraSalida":
        datos = {c: getattr(o, c) for c in ("id", "folio", "proveedor_id", "almacen_id", "estado", "fecha",
                                            "fecha_entrega_estimada", "subtotal", "impuestos", "total", "notas",
                                            "version")}
        datos["proveedor"], datos["almacen"] = o.proveedor.razon_social, o.almacen.codigo
        if con_detalles:
            datos["detalles"] = [DetalleOCSalida(id=d.id, producto_id=d.producto_id, cantidad=d.cantidad,
                                                 costo_unitario=d.costo_unitario,
                                                 cantidad_recibida=d.cantidad_recibida, importe=d.importe,
                                                 pendiente=d.pendiente, sku=d.producto.sku,
                                                 producto=d.producto.nombre) for d in o.detalles]
        return cls(**datos)


class CancelacionEntrada(Entrada):
    motivo: str = Field(min_length=3, max_length=300)


class LineaRecepcion(Entrada):
    detalle_oc_id: int
    cantidad: Decimal


class RecepcionEntrada(Entrada):
    lineas: list[LineaRecepcion]
    notas: str | None = Field(default=None, max_length=1000)


class RequisicionEntrada(Entrada):
    producto_id: int
    cantidad: Decimal = Field(gt=0)
    justificacion: str = Field(min_length=3, max_length=300)


def requisicion_salida(r: Requisicion) -> dict:
    return {"id": r.id, "folio": r.folio, "producto_id": r.producto_id, "sku": r.producto.sku,
            "producto": r.producto.nombre, "cantidad": r.cantidad, "justificacion": r.justificacion,
            "estado": r.estado, "solicitante": r.solicitante.nombre, "orden_compra_id": r.orden_compra_id,
            "creado_en": r.creado_en}


def recepcion_salida(r: Recepcion) -> dict:
    return {"id": r.id, "folio": r.folio, "orden_id": r.orden_id, "almacen_id": r.almacen_id, "fecha": r.fecha,
            "total": r.total, "notas": r.notas,
            "detalles": [{"producto_id": d.producto_id, "sku": d.producto.sku, "producto": d.producto.nombre,
                          "cantidad": d.cantidad, "costo_unitario": d.costo_unitario} for d in r.detalles]}


@router.get("/api/ordenes-compra")
def listar_ordenes(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("compras.consultar"))):
    consulta = select(OrdenCompra).join(Proveedor, OrdenCompra.proveedor_id == Proveedor.id)
    return BUSQUEDA_OC.buscar(db, consulta, params).mapear(lambda o: OrdenCompraSalida.de(o, False)).a_dict()


@router.post("/api/ordenes-compra", status_code=201, response_model=OrdenCompraSalida)
def crear_orden(datos: OrdenCompraEntrada, db: Session = Depends(get_db),
                _: Usuario = Depends(requiere("compras.crear"))):
    cuerpo = datos.model_dump(exclude={"requisiciones"})
    return OrdenCompraSalida.de(ordenes_compra.crear(db, cuerpo, datos.requisiciones))


@router.get("/api/ordenes-compra/{orden_id}", response_model=OrdenCompraSalida)
def obtener_orden(orden_id: int, db: Session = Depends(get_db), _: Usuario = Depends(requiere("compras.consultar"))):
    return OrdenCompraSalida.de(ordenes_compra.obtener(db, orden_id))


@router.post("/api/ordenes-compra/{orden_id}/aprobar", response_model=OrdenCompraSalida)
def aprobar_orden(orden_id: int, db: Session = Depends(get_db), _: Usuario = Depends(requiere("compras.aprobar"))):
    return OrdenCompraSalida.de(ordenes_compra.aprobar(db, orden_id))


@router.post("/api/ordenes-compra/{orden_id}/cancelar", response_model=OrdenCompraSalida)
def cancelar_orden(orden_id: int, datos: CancelacionEntrada, db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("compras.aprobar"))):
    return OrdenCompraSalida.de(ordenes_compra.cancelar(db, orden_id, datos.motivo))


@router.post("/api/ordenes-compra/{orden_id}/recepciones", status_code=201)
def recibir_orden(orden_id: int, datos: RecepcionEntrada, db: Session = Depends(get_db),
                  _: Usuario = Depends(requiere("compras.recibir"))):
    r = recepciones.recibir(db, orden_id, [l.model_dump() for l in datos.lineas], datos.notas)
    return recepcion_salida(r)


@router.get("/api/ordenes-compra/{orden_id}/recepciones")
def recepciones_de_orden(orden_id: int, db: Session = Depends(get_db),
                         _: Usuario = Depends(requiere("compras.consultar"))):
    return [recepcion_salida(r) for r in db.scalars(select(Recepcion).where(Recepcion.orden_id == orden_id)
                                                    .order_by(Recepcion.id))]


@router.get("/api/recepciones")
def listar_recepciones(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                       _: Usuario = Depends(requiere("compras.consultar"))):
    return BUSQUEDA_RECEPCION.buscar(db, select(Recepcion), params).mapear(recepcion_salida).a_dict()


@router.get("/api/productos/{producto_id}/historial-precios")
def historial_precios(producto_id: int, db: Session = Depends(get_db),
                      _: Usuario = Depends(requiere("compras.consultar"))):
    return ordenes_compra.historial_precios(db, producto_id)


@router.get("/api/requisiciones")
def listar_requisiciones(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                         _: Usuario = Depends(requiere("compras.consultar", "compras.requisitar"))):
    return BUSQUEDA_REQ.buscar(db, select(Requisicion), params).mapear(requisicion_salida).a_dict()


@router.post("/api/requisiciones", status_code=201)
def crear_requisicion(datos: RequisicionEntrada, db: Session = Depends(get_db),
                      _: Usuario = Depends(requiere("compras.requisitar"))):
    return requisicion_salida(requisiciones.crear(db, datos.producto_id, datos.cantidad, datos.justificacion))


@router.post("/api/requisiciones/{req_id}/aprobar")
def aprobar_requisicion(req_id: int, db: Session = Depends(get_db), _: Usuario = Depends(requiere("compras.aprobar"))):
    return requisicion_salida(requisiciones.resolver(db, req_id, True))


@router.post("/api/requisiciones/{req_id}/rechazar")
def rechazar_requisicion(req_id: int, db: Session = Depends(get_db),
                         _: Usuario = Depends(requiere("compras.aprobar"))):
    return requisicion_salida(requisiciones.resolver(db, req_id, False))
