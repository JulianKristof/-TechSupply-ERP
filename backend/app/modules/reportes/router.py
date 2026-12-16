"""ReporteController: catálogo, generación, descarga, programación y panel de indicadores."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.modules.reportes.service import indicadores
from app.shared.auth import auth_service
from app.shared.auth.deps import requiere, usuario_actual
from app.shared.auth.models import Usuario
from app.shared.errores import NoEncontrado, SinPermiso
from app.shared.esquemas import Entrada
from app.shared.reporting import FORMATOS, ArchivoReporte, ReporteProgramado, primer_dia_mes, reportes
from app.shared.search import parsear_filtros

router = APIRouter(prefix="/api/reportes", tags=["Reportes"])

PARAMETROS_RESERVADOS = {"formato", "f", "segundo_plano"}


class ProgramacionEntrada(Entrada):
    reporte_id: str
    parametros: dict = {}
    frecuencia: Literal["DIARIA", "SEMANAL", "MENSUAL"]
    formato: Literal["pdf", "xlsx", "csv"] = "pdf"
    destinatarios: list[int | str] = Field(default_factory=list)


def archivo_salida(a: ArchivoReporte) -> dict:
    return {"id": a.id, "reporte_id": a.reporte_id, "formato": a.formato, "estado": a.estado,
            "nombre_archivo": a.nombre_archivo, "parametros": a.parametros, "error": a.error,
            "creado_en": a.creado_en, "terminado_en": a.terminado_en}


@router.get("", summary="Reportes disponibles para el rol del usuario")
def listar(usuario: Usuario = Depends(usuario_actual)):
    return [d.a_dict() for d in reportes.listar_reportes(usuario)]


@router.get("/indicadores", summary="Panel de indicadores (dashboard)")
def panel(fecha_inicio: date | None = None, fecha_fin: date | None = None, almacen_id: int | None = None,
          db: Session = Depends(get_db), _: Usuario = Depends(requiere("reportes.dashboard"))):
    return indicadores.panel(db, fecha_inicio or primer_dia_mes(), fecha_fin or date.today(), almacen_id)


@router.get("/archivos", summary="Reportes generados en segundo plano o programados")
def mis_archivos(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    return [archivo_salida(a) for a in db.scalars(select(ArchivoReporte).where(ArchivoReporte.usuario_id == usuario.id)
                                                  .order_by(ArchivoReporte.id.desc()).limit(30))]


@router.get("/archivos/{archivo_id}", summary="Descargar un reporte generado")
def descargar_archivo(archivo_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    a = db.get(ArchivoReporte, archivo_id)
    if a is None:
        raise NoEncontrado("El archivo no existe")
    reportes.verificar_acceso(usuario, a.reporte_id)
    if a.usuario_id not in (None, usuario.id) and not auth_service.tiene_permiso(usuario, "reportes.administrar"):
        raise SinPermiso("El archivo pertenece a otro usuario")
    if a.estado != "LISTO" or not a.ruta:
        return JSONResponse(archivo_salida(a) | {"creado_en": str(a.creado_en), "terminado_en": str(a.terminado_en)},
                            status_code=202)
    ruta = Path(a.ruta).resolve()
    if settings.storage_dir.resolve() not in ruta.parents or not ruta.exists():
        raise NoEncontrado("El archivo ya no está disponible")
    return FileResponse(ruta, media_type=FORMATOS[a.formato], filename=a.nombre_archivo)


@router.get("/programados")
def listar_programados(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    consulta = select(ReporteProgramado).where(ReporteProgramado.activo.is_(True)).order_by(ReporteProgramado.id)
    if not auth_service.tiene_permiso(usuario, "reportes.administrar"):
        consulta = consulta.where(ReporteProgramado.creado_por == usuario.id)
    return [{"id": p.id, "reporte_id": p.reporte_id, "parametros": p.parametros, "formato": p.formato,
             "frecuencia": p.frecuencia, "destinatarios": p.destinatarios, "proximo_envio": p.proximo_envio}
            for p in db.scalars(consulta)]


@router.post("/programados", status_code=201, summary="Programar un reporte periódico")
def programar(datos: ProgramacionEntrada, db: Session = Depends(get_db),
              usuario: Usuario = Depends(requiere("reportes.programar"))):
    destinatarios = datos.destinatarios or [usuario.id]
    p = reportes.programar(db, datos.reporte_id, datos.parametros, datos.frecuencia, destinatarios, datos.formato,
                           usuario)
    return {"id": p.id, "proximo_envio": p.proximo_envio}


@router.delete("/programados/{prog_id}", status_code=204)
def cancelar_programado(prog_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    p = db.get(ReporteProgramado, prog_id)
    if p is None:
        raise NoEncontrado("La programación no existe")
    if p.creado_por != usuario.id and not auth_service.tiene_permiso(usuario, "reportes.administrar"):
        raise SinPermiso()
    p.activo = False
    db.commit()
    return Response(status_code=204)


@router.get("/{reporte_id}", summary="Generar un reporte (json, csv, xlsx o pdf)")
def generar(reporte_id: str, request: Request, formato: Literal["json", "csv", "xlsx", "pdf"] = "json",
            f: list[str] | None = Query(default=None, description="Filtros campo:operador:valor sobre las columnas"),
            db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    """Los parámetros del reporte se envían como query string (p. ej. ?fecha_inicio=2026-11-01).

    Si tarda más de 5 s responde 202 con el id del archivo; se avisa al usuario al terminar.
    """
    parametros = {k: v for k, v in request.query_params.items() if k not in PARAMETROS_RESERVADOS}
    contenido, pendiente = reportes.generar_con_umbral(db, usuario, reporte_id, parametros, formato,
                                                       parsear_filtros(f))
    if pendiente is not None:
        return JSONResponse({"detalle": "El reporte se está generando; recibirá un aviso cuando esté listo.",
                             "archivo_id": pendiente.id}, status_code=202)
    if formato == "json":
        return contenido.a_dict()
    nombre = reportes.nombre_archivo(reporte_id, formato)
    return Response(contenido, media_type=FORMATOS[formato],
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})
