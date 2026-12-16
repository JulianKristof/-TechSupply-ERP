"""Controladores de Contabilidad: cuentas, pólizas, cuentas por pagar/cobrar y pagos."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Header, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.modules.compras.models import Proveedor
from app.modules.contabilidad.models import CuentaContable, CuentaPorCobrar, CuentaPorPagar, Pago, Poliza
from app.modules.contabilidad.service import Asiento, pagos, polizas
from app.modules.ventas.models import Cliente
from app.shared.auth.deps import requiere
from app.shared.auth.models import Usuario
from app.shared.crud import CrudService, crear_router_crud
from app.shared.errores import NoEncontrado
from app.shared.esquemas import Entrada, SalidaCatalogo
from app.shared.search import ParametrosBusqueda, SearchService, parametros_busqueda
from app.shared.validation import Obligatorio, Patron, Unico, Validador

router = APIRouter(tags=["Contabilidad"])


class CuentaContableService(CrudService):
    modelo = CuentaContable
    recurso = "contabilidad"
    validador = Validador(Obligatorio("codigo", "nombre", "tipo", "naturaleza"),
                          Patron("codigo", r"\d{3,10}", "CODIGO_FORMATO", "El código es numérico (3 a 10 dígitos)."),
                          Unico(CuentaContable, "codigo", "CODIGO_DUPLICADO", "La cuenta ya existe."))
    busqueda = SearchService.para_modelo(CuentaContable, ["id", "codigo", "nombre", "tipo", "naturaleza", "activo"],
                                         campos_texto=["codigo", "nombre"], orden_defecto="codigo")


class CuentaEntrada(Entrada):
    codigo: str = Field(max_length=20)
    nombre: str = Field(max_length=120)
    tipo: Literal["ACTIVO", "PASIVO", "CAPITAL", "INGRESO", "COSTO", "GASTO"]
    naturaleza: Literal["DEUDORA", "ACREEDORA"]


class CuentaSalida(SalidaCatalogo):
    codigo: str
    nombre: str
    tipo: str
    naturaleza: str


crear_router_crud(CuentaContableService(), "/api/cuentas-contables", CuentaEntrada, CuentaSalida, "Contabilidad",
                  router)

BUSQUEDA_POLIZAS = SearchService.para_modelo(Poliza, ["id", "folio", "tipo", "fecha", "referencia_tipo",
                                                      "referencia_id", "total"], campos_texto=["folio", "concepto"],
                                             orden_defecto="-id", concepto=Poliza.concepto)
BUSQUEDA_CXP = SearchService.para_modelo(CuentaPorPagar, ["id", "proveedor_id", "estado", "fecha", "vencimiento",
                                                          "saldo", "monto"], campos_texto=["concepto"],
                                         orden_defecto="vencimiento", concepto=CuentaPorPagar.concepto,
                                         proveedor=Proveedor.razon_social)
BUSQUEDA_CXC = SearchService.para_modelo(CuentaPorCobrar, ["id", "cliente_id", "estado", "fecha", "vencimiento",
                                                           "saldo", "monto"], campos_texto=["concepto"],
                                         orden_defecto="vencimiento", concepto=CuentaPorCobrar.concepto,
                                         cliente=Cliente.nombre)
BUSQUEDA_PAGOS = SearchService.para_modelo(Pago, ["id", "tipo", "fecha", "metodo", "monto"], orden_defecto="-id")


def poliza_salida(p: Poliza, con_movimientos: bool = True) -> dict:
    datos = {"id": p.id, "folio": p.folio, "tipo": p.tipo, "fecha": p.fecha, "concepto": p.concepto,
             "referencia_tipo": p.referencia_tipo, "referencia_id": p.referencia_id, "total": p.total}
    if con_movimientos:
        datos["movimientos"] = [{"cuenta": m.cuenta.codigo, "nombre": m.cuenta.nombre, "cargo": m.cargo,
                                 "abono": m.abono} for m in p.movimientos]
    return datos


def cxp_salida(c: CuentaPorPagar) -> dict:
    return {"id": c.id, "proveedor_id": c.proveedor_id, "proveedor": c.proveedor.razon_social,
            "concepto": c.concepto, "monto": c.monto, "saldo": c.saldo, "fecha": c.fecha,
            "vencimiento": c.vencimiento, "estado": c.estado, "vencida": c.estado == "PENDIENTE" and c.vencimiento < date.today()}


def cxc_salida(c: CuentaPorCobrar) -> dict:
    return {"id": c.id, "cliente_id": c.cliente_id, "cliente": c.cliente.nombre, "concepto": c.concepto,
            "monto": c.monto, "saldo": c.saldo, "fecha": c.fecha, "vencimiento": c.vencimiento, "estado": c.estado,
            "vencida": c.estado == "PENDIENTE" and c.vencimiento < date.today()}


def pago_salida(p: Pago) -> dict:
    return {"id": p.id, "tipo": p.tipo, "monto": p.monto, "fecha": p.fecha, "metodo": p.metodo,
            "referencia": p.referencia, "cuenta_por_pagar_id": p.cuenta_por_pagar_id,
            "cuenta_por_cobrar_id": p.cuenta_por_cobrar_id, "poliza_id": p.poliza_id}


class MovimientoPolizaEntrada(Entrada):
    cuenta: str
    cargo: Decimal = Field(default=Decimal("0"), ge=0)
    abono: Decimal = Field(default=Decimal("0"), ge=0)


class PolizaEntrada(Entrada):
    tipo: Literal["INGRESO", "EGRESO", "DIARIO"] = "DIARIO"
    fecha: date | None = None
    concepto: str = Field(min_length=3, max_length=250)
    movimientos: list[MovimientoPolizaEntrada] = Field(min_length=2)


class PagoEntrada(Entrada):
    tipo: Literal["PAGO", "COBRO"]
    cuenta_id: int
    monto: Decimal = Field(gt=0)
    metodo: Literal["TRANSFERENCIA", "EFECTIVO", "CHEQUE", "TARJETA"]
    referencia: str | None = Field(default=None, max_length=60)


@router.get("/api/polizas")
def listar_polizas(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("contabilidad.consultar"))):
    return BUSQUEDA_POLIZAS.buscar(db, select(Poliza), params).mapear(lambda p: poliza_salida(p, False)).a_dict()


@router.get("/api/polizas/{poliza_id}")
def obtener_poliza(poliza_id: int, db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("contabilidad.consultar"))):
    p = db.get(Poliza, poliza_id)
    if p is None:
        raise NoEncontrado("La póliza no existe")
    return poliza_salida(p)


@router.post("/api/polizas", status_code=201, summary="Registrar una póliza manual (debe cuadrar)")
def crear_poliza(datos: PolizaEntrada, db: Session = Depends(get_db),
                 _: Usuario = Depends(requiere("contabilidad.crear"))):
    p = polizas.registrar(db, datos.tipo, datos.concepto,
                          [Asiento(m.cuenta, m.cargo, m.abono) for m in datos.movimientos], "Manual", None, datos.fecha)
    db.commit()
    return poliza_salida(p)


@router.get("/api/cuentas-por-pagar")
def listar_cxp(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
               _: Usuario = Depends(requiere("contabilidad.consultar"))):
    consulta = select(CuentaPorPagar).join(Proveedor, CuentaPorPagar.proveedor_id == Proveedor.id)
    return BUSQUEDA_CXP.buscar(db, consulta, params).mapear(cxp_salida).a_dict()


@router.get("/api/cuentas-por-cobrar")
def listar_cxc(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
               _: Usuario = Depends(requiere("contabilidad.consultar", "ventas.consultar"))):
    consulta = select(CuentaPorCobrar).join(Cliente, CuentaPorCobrar.cliente_id == Cliente.id)
    return BUSQUEDA_CXC.buscar(db, consulta, params).mapear(cxc_salida).a_dict()


@router.get("/api/pagos")
def listar_pagos(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                 _: Usuario = Depends(requiere("contabilidad.consultar"))):
    return BUSQUEDA_PAGOS.buscar(db, select(Pago), params).mapear(pago_salida).a_dict()


@router.post("/api/pagos", status_code=201, summary="Registrar pago a proveedor o cobro a cliente (idempotente)")
def registrar_pago(datos: PagoEntrada, response: Response, db: Session = Depends(get_db),
                   idempotency_key: str | None = Header(default=None, max_length=64),
                   _: Usuario = Depends(requiere("contabilidad.pagos"))):
    pago, creado = pagos.registrar(db, datos.tipo, datos.cuenta_id, datos.monto, datos.metodo, datos.referencia,
                                   idempotency_key)
    if not creado:
        response.status_code = 200
    return pago_salida(pago)
