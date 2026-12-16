"""Controladores de Inventario: ProductoController, AlmacenController, ExistenciaController."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.modules.inventario.models import Almacen, Existencia, MovimientoInventario, Producto
from app.modules.inventario.service import (BUSQUEDA_EXISTENCIAS, BUSQUEDA_MOVIMIENTOS, almacenes, existencias,
                                            productos)
from app.shared.auth.deps import requiere
from app.shared.auth.models import Usuario
from app.shared.crud import crear_router_crud
from app.shared.esquemas import Entrada, Salida, SalidaCatalogo
from app.shared.search import ParametrosBusqueda, parametros_busqueda

router = APIRouter(tags=["Inventario"])


class ProductoEntrada(Entrada):
    sku: str = Field(max_length=40)
    nombre: str = Field(max_length=150)
    descripcion: str | None = None
    categoria: str = Field(max_length=60)
    unidad: str = Field(default="PZA", max_length=10)
    precio_venta: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    stock_minimo: Decimal = Field(default=Decimal("0"), ge=0)
    proveedor_id: int | None = None


class ProductoSalida(SalidaCatalogo):
    sku: str
    nombre: str
    descripcion: str | None
    categoria: str
    unidad: str
    precio_venta: Decimal
    costo_promedio: Decimal
    stock_minimo: Decimal
    proveedor_id: int | None


class AlmacenEntrada(Entrada):
    codigo: str = Field(max_length=20)
    nombre: str = Field(max_length=100)
    sede: str = Field(max_length=100)
    direccion: str | None = Field(default=None, max_length=200)


class AlmacenSalida(SalidaCatalogo):
    codigo: str
    nombre: str
    sede: str
    direccion: str | None


class MovimientoEntrada(Entrada):
    producto_id: int
    almacen_id: int
    tipo: Literal["ENTRADA", "SALIDA", "AJUSTE"]
    cantidad: Decimal | None = Field(default=None, gt=0)
    cantidad_contada: Decimal | None = Field(default=None, ge=0)
    motivo: str = Field(max_length=200)


class MovimientoSalida(Salida):
    id: int
    fecha: datetime
    producto_id: int
    almacen_id: int
    tipo: str
    cantidad: Decimal
    costo_unitario: Decimal
    existencia_resultante: Decimal
    motivo: str
    referencia_tipo: str | None
    referencia_id: int | None
    usuario_id: int | None
    sku: str | None = None
    producto: str | None = None
    almacen: str | None = None

    @classmethod
    def de(cls, m: MovimientoInventario) -> "MovimientoSalida":
        campos = {k: getattr(m, k) for k in cls.model_fields if k not in ("sku", "producto", "almacen")}
        return cls(**campos, sku=m.producto.sku, producto=m.producto.nombre, almacen=m.almacen.codigo)


crear_router_crud(productos, "/api/productos", ProductoEntrada, ProductoSalida, "Inventario", router)
crear_router_crud(almacenes, "/api/almacenes", AlmacenEntrada, AlmacenSalida, "Inventario", router)


@router.get("/api/existencias", summary="Existencias por producto y almacén")
def listar_existencias(params: ParametrosBusqueda = Depends(parametros_busqueda),
                       bajo_minimo: bool = Query(False, description="Solo existencias en o por debajo del mínimo"),
                       db: Session = Depends(get_db), _: Usuario = Depends(requiere("inventario.consultar"))):
    consulta = (select(Existencia).join(Producto, Existencia.producto_id == Producto.id)
                .join(Almacen, Existencia.almacen_id == Almacen.id)
                .where(Producto.activo.is_(True), Almacen.activo.is_(True)))
    if bajo_minimo:
        consulta = consulta.where(Producto.stock_minimo > 0, Existencia.cantidad <= Producto.stock_minimo)
    if not params.orden:
        consulta = consulta.order_by(Producto.sku, Almacen.codigo)
    pagina = BUSQUEDA_EXISTENCIAS.buscar(db, consulta, params)
    return pagina.mapear(lambda e: {
        "id": e.id, "producto_id": e.producto_id, "sku": e.producto.sku, "nombre": e.producto.nombre,
        "categoria": e.producto.categoria, "almacen_id": e.almacen_id, "almacen": e.almacen.codigo,
        "cantidad": e.cantidad, "stock_minimo": e.producto.stock_minimo,
        "bajo_minimo": e.producto.stock_minimo > 0 and e.cantidad <= e.producto.stock_minimo,
        "valor": (e.cantidad * e.producto.costo_promedio).quantize(Decimal("0.01")),
    }).a_dict()


@router.get("/api/productos/{producto_id}/disponibilidad", summary="Disponibilidad de un producto por almacén")
def disponibilidad(producto_id: int, db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("inventario.consultar", "ventas.consultar"))):
    return existencias.disponibilidad(db, producto_id)


@router.get("/api/movimientos", summary="Historial de movimientos de inventario")
def listar_movimientos(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                       _: Usuario = Depends(requiere("inventario.consultar"))):
    consulta = select(MovimientoInventario).join(Producto, MovimientoInventario.producto_id == Producto.id)
    return BUSQUEDA_MOVIMIENTOS.buscar(db, consulta, params).mapear(MovimientoSalida.de).a_dict()


@router.post("/api/movimientos", status_code=201, response_model=MovimientoSalida,
             summary="Registrar entrada, salida o ajuste (conteo)")
def registrar_movimiento(datos: MovimientoEntrada, db: Session = Depends(get_db),
                         _: Usuario = Depends(requiere("inventario.movimientos"))):
    r = existencias.movimiento_manual(db, datos.producto_id, datos.almacen_id, datos.tipo, datos.cantidad,
                                      datos.motivo, datos.cantidad_contada)
    return MovimientoSalida.de(r.movimiento)
