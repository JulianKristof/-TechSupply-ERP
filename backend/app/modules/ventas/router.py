"""Controladores de Ventas: ClienteController, OrdenVentaController, FacturaController."""
from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, Header, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.modules.contabilidad.service import cuentas
from app.modules.ventas.models import Cliente, Factura, OrdenVenta
from app.modules.ventas.service import BUSQUEDA_FACTURAS, BUSQUEDA_OV, clientes, ordenes_venta
from app.shared.auth.deps import requiere
from app.shared.auth.models import Usuario
from app.shared.crud import crear_router_crud
from app.shared.esquemas import Entrada, SalidaCatalogo
from app.shared.search import ParametrosBusqueda, parametros_busqueda

router = APIRouter(tags=["Ventas"])


class ClienteEntrada(Entrada):
    rfc: str = Field(max_length=13)
    nombre: str = Field(max_length=150)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    direccion: str | None = Field(default=None, max_length=200)
    limite_credito: Decimal = Field(default=Decimal("0"), ge=0)
    dias_credito: int = Field(default=0, ge=0)


class ClienteSalida(SalidaCatalogo):
    rfc: str
    nombre: str
    correo: str | None
    telefono: str | None
    direccion: str | None
    limite_credito: Decimal
    dias_credito: int


crear_router_crud(clientes, "/api/clientes", ClienteEntrada, ClienteSalida, "Ventas", router)


class LineaVenta(Entrada):
    producto_id: int
    cantidad: Decimal = Field(gt=0)
    descuento_pct: Decimal = Field(default=Decimal("0"), ge=0, le=1)


class VentaEntrada(Entrada):
    cliente_id: int
    almacen_id: int
    lineas: list[LineaVenta] = Field(min_length=1)
    notas: str | None = Field(default=None, max_length=1000)


class CancelacionEntrada(Entrada):
    motivo: str = Field(min_length=3, max_length=300)


def orden_salida(o: OrdenVenta, con_detalles: bool = True) -> dict:
    datos = {
        "id": o.id, "folio": o.folio, "fecha": o.fecha, "estado": o.estado, "cliente_id": o.cliente_id,
        "cliente": o.cliente.nombre, "almacen_id": o.almacen_id, "almacen": o.almacen.codigo,
        "vendedor": o.vendedor.nombre if o.vendedor else None, "subtotal": o.subtotal, "descuento": o.descuento,
        "impuestos": o.impuestos, "total": o.total, "notas": o.notas,
    }
    if con_detalles:
        datos["detalles"] = [{"producto_id": d.producto_id, "sku": d.producto.sku, "producto": d.producto.nombre,
                              "cantidad": d.cantidad, "precio_unitario": d.precio_unitario,
                              "descuento_pct": d.descuento_pct, "descuento_importe": d.descuento_importe,
                              "importe": d.importe} for d in o.detalles]
    return datos


def factura_salida(f: Factura) -> dict:
    return {"id": f.id, "folio": f.folio, "fecha": f.fecha, "orden_venta_id": f.orden_venta_id,
            "pedido": f.orden.folio, "cliente": f.cliente.nombre, "subtotal": f.subtotal, "impuestos": f.impuestos,
            "total": f.total, "estado": f.estado}


@router.get("/api/clientes/{cliente_id}/credito")
def credito_cliente(cliente_id: int, db: Session = Depends(get_db), _: Usuario = Depends(requiere("ventas.consultar"))):
    c = clientes.obtener_por_id(db, cliente_id)
    saldo = cuentas.saldo_cliente(db, cliente_id)
    return {"limite_credito": c.limite_credito, "saldo": saldo, "dias_credito": c.dias_credito,
            "disponible": c.limite_credito - saldo if c.dias_credito > 0 else None}


@router.post("/api/pedidos/cotizar", summary="Calcular importes, descuentos e impuestos sin guardar")
def cotizar(datos: VentaEntrada, db: Session = Depends(get_db), _: Usuario = Depends(requiere("ventas.crear"))):
    return ordenes_venta.cotizar(db, datos.model_dump()).a_dict()


@router.post("/api/pedidos", status_code=201, summary="Registrar una venta (Escenario 1)")
def registrar_pedido(datos: VentaEntrada, response: Response, db: Session = Depends(get_db),
                     idempotency_key: str | None = Header(default=None, max_length=64),
                     _: Usuario = Depends(requiere("ventas.crear"))):
    orden, creada = ordenes_venta.registrar(db, datos.model_dump(), idempotency_key)
    if not creada:
        response.status_code = 200
    return orden_salida(orden)


@router.get("/api/pedidos")
def listar_pedidos(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("ventas.consultar"))):
    consulta = select(OrdenVenta).join(Cliente, OrdenVenta.cliente_id == Cliente.id)
    return BUSQUEDA_OV.buscar(db, consulta, params).mapear(lambda o: orden_salida(o, False)).a_dict()


@router.get("/api/pedidos/{orden_id}")
def obtener_pedido(orden_id: int, db: Session = Depends(get_db), _: Usuario = Depends(requiere("ventas.consultar"))):
    return orden_salida(ordenes_venta.obtener(db, orden_id))


@router.post("/api/pedidos/{orden_id}/cancelar")
def cancelar_pedido(orden_id: int, datos: CancelacionEntrada, db: Session = Depends(get_db),
                    _: Usuario = Depends(requiere("ventas.cancelar"))):
    return orden_salida(ordenes_venta.cancelar(db, orden_id, datos.motivo))


@router.post("/api/pedidos/{orden_id}/facturar", status_code=201)
def facturar_pedido(orden_id: int, db: Session = Depends(get_db), _: Usuario = Depends(requiere("ventas.facturar"))):
    return factura_salida(ordenes_venta.facturar(db, orden_id))


@router.get("/api/facturas")
def listar_facturas(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                    _: Usuario = Depends(requiere("ventas.consultar", "contabilidad.consultar"))):
    return BUSQUEDA_FACTURAS.buscar(db, select(Factura), params).mapear(factura_salida).a_dict()
