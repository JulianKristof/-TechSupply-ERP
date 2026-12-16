"""Controladores de Recursos Humanos: EmpleadoController, asistencia, vacaciones y nómina."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.modules.rrhh.models import Asistencia, Empleado, Nomina, SolicitudVacaciones
from app.modules.rrhh.service import (BUSQUEDA_ASISTENCIA, BUSQUEDA_NOMINAS, BUSQUEDA_VACACIONES, asistencias,
                                      empleados, nominas, vacaciones)
from app.shared.auth import auth_service
from app.shared.auth.deps import requiere, usuario_actual
from app.shared.auth.models import Usuario
from app.shared.crud import crear_router_crud
from app.shared.errores import NoEncontrado, SinPermiso
from app.shared.esquemas import Entrada, SalidaCatalogo
from app.shared.search import ParametrosBusqueda, parametros_busqueda

router = APIRouter(tags=["Recursos humanos"])


class EmpleadoEntrada(Entrada):
    numero: str = Field(max_length=20)
    nombre: str = Field(max_length=150)
    rfc: str = Field(max_length=13)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    departamento: str = Field(max_length=60)
    puesto: str = Field(max_length=80)
    sede: str | None = Field(default=None, max_length=100)
    salario_mensual: Decimal = Field(gt=0)
    fecha_ingreso: date
    usuario_id: int | None = None


class EmpleadoSalida(SalidaCatalogo):
    numero: str
    nombre: str
    rfc: str
    correo: str | None
    telefono: str | None
    departamento: str
    puesto: str
    sede: str | None
    salario_mensual: Decimal
    fecha_ingreso: date
    usuario_id: int | None


crear_router_crud(empleados, "/api/empleados", EmpleadoEntrada, EmpleadoSalida, "Recursos humanos", router)


class AsistenciaEntrada(Entrada):
    empleado_id: int
    tipo: Literal["ENTRADA", "SALIDA"]
    observaciones: str | None = Field(default=None, max_length=200)


class VacacionesEntrada(Entrada):
    empleado_id: int
    fecha_inicio: date
    fecha_fin: date
    comentario: str | None = Field(default=None, max_length=300)


class ResolucionEntrada(Entrada):
    aprobar: bool
    comentario: str | None = Field(default=None, max_length=300)


class NominaEntrada(Entrada):
    periodo_inicio: date
    periodo_fin: date
    fecha_pago: date
    descontar_faltas: bool = False


def asistencia_salida(a: Asistencia) -> dict:
    return {"id": a.id, "empleado_id": a.empleado_id, "empleado": a.empleado.nombre, "fecha": a.fecha,
            "hora_entrada": a.hora_entrada, "hora_salida": a.hora_salida, "observaciones": a.observaciones}


def vacaciones_salida(s: SolicitudVacaciones) -> dict:
    return {"id": s.id, "empleado_id": s.empleado_id, "empleado": s.empleado.nombre, "fecha_inicio": s.fecha_inicio,
            "fecha_fin": s.fecha_fin, "dias": s.dias, "estado": s.estado, "comentario": s.comentario,
            "creado_en": s.creado_en}


def nomina_salida(n: Nomina, con_detalles: bool = True) -> dict:
    datos = {"id": n.id, "folio": n.folio, "periodo_inicio": n.periodo_inicio, "periodo_fin": n.periodo_fin,
             "fecha_pago": n.fecha_pago, "total": n.total, "poliza_id": n.poliza_id, "empleados": len(n.detalles)}
    if con_detalles:
        datos["detalles"] = [{"empleado": d.empleado.nombre, "numero": d.empleado.numero,
                              "dias_pagados": d.dias_pagados, "salario_diario": d.salario_diario, "faltas": d.faltas,
                              "percepciones": d.percepciones, "deducciones": d.deducciones, "neto": d.neto}
                             for d in n.detalles]
    return datos


def _puede_operar_empleado(db: Session, usuario: Usuario, empleado_id: int) -> None:
    """RR. HH. opera sobre cualquier empleado; los demás, solo sobre su propio registro."""
    if auth_service.tiene_permiso(usuario, "rrhh.editar"):
        return
    e = db.get(Empleado, empleado_id)
    if e is None or e.usuario_id != usuario.id:
        raise SinPermiso("Solo puede registrar movimientos de su propio expediente")


@router.get("/api/mi-expediente")
def mi_expediente(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    e = db.scalar(select(Empleado).where(Empleado.usuario_id == usuario.id))
    if e is None:
        raise NoEncontrado("Su usuario no está vinculado a un empleado")
    return {**EmpleadoSalida.model_validate(e).model_dump(), "vacaciones": vacaciones.saldo(db, e)}


@router.get("/api/empleados/{empleado_id}/vacaciones/saldo")
def saldo_vacaciones(empleado_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    _puede_operar_empleado(db, usuario, empleado_id)
    return vacaciones.saldo(db, empleados.obtener_por_id(db, empleado_id))


@router.get("/api/asistencias")
def listar_asistencias(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                       _: Usuario = Depends(requiere("rrhh.consultar"))):
    consulta = select(Asistencia).join(Empleado, Asistencia.empleado_id == Empleado.id)
    return BUSQUEDA_ASISTENCIA.buscar(db, consulta, params).mapear(asistencia_salida).a_dict()


@router.post("/api/asistencias", status_code=201)
def registrar_asistencia(datos: AsistenciaEntrada, db: Session = Depends(get_db),
                         usuario: Usuario = Depends(usuario_actual)):
    _puede_operar_empleado(db, usuario, datos.empleado_id)
    return asistencia_salida(asistencias.registrar(db, datos.empleado_id, datos.tipo,
                                                   observaciones=datos.observaciones))


@router.get("/api/vacaciones")
def listar_vacaciones(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                      _: Usuario = Depends(requiere("rrhh.consultar"))):
    consulta = select(SolicitudVacaciones).join(Empleado, SolicitudVacaciones.empleado_id == Empleado.id)
    return BUSQUEDA_VACACIONES.buscar(db, consulta, params).mapear(vacaciones_salida).a_dict()


@router.post("/api/vacaciones", status_code=201)
def solicitar_vacaciones(datos: VacacionesEntrada, db: Session = Depends(get_db),
                         usuario: Usuario = Depends(usuario_actual)):
    _puede_operar_empleado(db, usuario, datos.empleado_id)
    return vacaciones_salida(vacaciones.solicitar(db, datos.empleado_id, datos.fecha_inicio, datos.fecha_fin,
                                                  datos.comentario))


@router.post("/api/vacaciones/{solicitud_id}/resolver")
def resolver_vacaciones(solicitud_id: int, datos: ResolucionEntrada, db: Session = Depends(get_db),
                        _: Usuario = Depends(requiere("rrhh.aprobar"))):
    return vacaciones_salida(vacaciones.resolver(db, solicitud_id, datos.aprobar, datos.comentario))


@router.get("/api/nominas")
def listar_nominas(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("rrhh.consultar", "contabilidad.consultar"))):
    return BUSQUEDA_NOMINAS.buscar(db, select(Nomina), params).mapear(lambda n: nomina_salida(n, False)).a_dict()


@router.get("/api/nominas/{nomina_id}")
def obtener_nomina(nomina_id: int, db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("rrhh.consultar", "contabilidad.consultar"))):
    n = db.get(Nomina, nomina_id)
    if n is None:
        raise NoEncontrado("La nómina no existe")
    return nomina_salida(n)


@router.post("/api/nominas", status_code=201)
def generar_nomina(datos: NominaEntrada, db: Session = Depends(get_db),
                   _: Usuario = Depends(requiere("rrhh.nomina"))):
    return nomina_salida(nominas.generar(db, datos.periodo_inicio, datos.periodo_fin, datos.fecha_pago,
                                         datos.descontar_faltas))
