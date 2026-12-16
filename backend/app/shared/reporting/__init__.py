"""Componente de Reportería (sección 9.5).

Agregar un reporte nuevo = registrar una `DefinicionReporte` (consulta + parámetros +
columnas + totales + permisos), no programar una pantalla nueva.

- Exporta a JSON (para la interfaz), CSV, Excel (.xlsx) y PDF.
- Usa Búsqueda Avanzada para filtrar el resultado por cualquier columna del reporte.
- Si un reporte tarda más del umbral (5 s, RNF-02) se termina en segundo plano y se
  avisa al usuario con Notificaciones cuando está listo.
- Permite programar reportes periódicos (diario, semanal, mensual).
"""
from __future__ import annotations

import csv
import io
import logging
import uuid
from abc import ABC, abstractmethod
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError as FuturoTimeout
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, column, func, select, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.config import settings
from app.database import Base, SessionLocal
from app.shared.auth import auth_service
from app.shared.auth.models import Rol, Usuario
from app.shared.errores import ErrorCampo, ErrorValidacion, NoEncontrado, SinPermiso
from app.shared.notifications import notificaciones
from app.shared.search import Filtro, SearchService
from app.shared.serializacion import valor_json

log = logging.getLogger("erp.reportes")

FORMATOS = {
    "json": "application/json",
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}
TIPOS_SQL = {"texto": String(), "entero": Integer(), "cantidad": Numeric(), "dinero": Numeric(),
             "porcentaje": Numeric(), "fecha": Date()}
FRECUENCIAS = {"DIARIA": timedelta(days=1), "SEMANAL": timedelta(weeks=1), "MENSUAL": timedelta(days=30)}


# ------------------------------------------------------------------ definición
@dataclass
class Parametro:
    nombre: str
    tipo: str  # fecha | entero | decimal | texto
    etiqueta: str
    defecto: Any = None  # valor o función sin argumentos
    obligatorio: bool = False
    opciones: list[str] | None = None

    def valor_defecto(self):
        return self.defecto() if callable(self.defecto) else self.defecto


@dataclass
class Columna:
    clave: str
    etiqueta: str
    tipo: str = "texto"  # texto | entero | cantidad | dinero | fecha | porcentaje


@dataclass
class DefinicionReporte:
    id: str
    nombre: str
    modulo: str
    descripcion: str
    consulta: str  # SQL con parámetros enlazados :nombre
    columnas: list[Columna]
    parametros: list[Parametro] = field(default_factory=list)
    totales: list[str] = field(default_factory=list)
    permisos: tuple[str, ...] = ("reportes.consultar",)
    orden_defecto: str | None = None

    def a_dict(self) -> dict:
        return {
            "id": self.id, "nombre": self.nombre, "modulo": self.modulo, "descripcion": self.descripcion,
            "columnas": [c.__dict__ for c in self.columnas], "totales": self.totales,
            "parametros": [{"nombre": p.nombre, "tipo": p.tipo, "etiqueta": p.etiqueta,
                            "defecto": valor_json(p.valor_defecto()), "obligatorio": p.obligatorio,
                            "opciones": p.opciones} for p in self.parametros],
        }


@dataclass
class ResultadoReporte:
    definicion: DefinicionReporte
    parametros: dict
    filas: list[dict]
    totales: dict
    generado_en: datetime

    def a_dict(self) -> dict:
        return {
            "reporte": self.definicion.a_dict(),
            "parametros": {k: valor_json(v) for k, v in self.parametros.items()},
            "filas": [{k: valor_json(v) for k, v in f.items()} for f in self.filas],
            "totales": {k: valor_json(v) for k, v in self.totales.items()},
            "generado_en": self.generado_en.isoformat(),
        }


# ------------------------------------------------------------------ persistencia
class ArchivoReporte(Base):
    __tablename__ = "archivo_reporte"

    id: Mapped[int] = mapped_column(primary_key=True)
    reporte_id: Mapped[str] = mapped_column(String(60))
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    formato: Mapped[str] = mapped_column(String(5))
    parametros: Mapped[dict] = mapped_column(JSONB, default=dict)
    estado: Mapped[str] = mapped_column(String(12), default="PENDIENTE")  # PENDIENTE / LISTO / ERROR
    nombre_archivo: Mapped[str | None] = mapped_column(String(200))
    ruta: Mapped[str | None] = mapped_column(String(300))
    error: Mapped[str | None] = mapped_column(Text)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    terminado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ReporteProgramado(Base):
    __tablename__ = "reporte_programado"

    id: Mapped[int] = mapped_column(primary_key=True)
    reporte_id: Mapped[str] = mapped_column(String(60))
    parametros: Mapped[dict] = mapped_column(JSONB, default=dict)
    formato: Mapped[str] = mapped_column(String(5), default="pdf")
    frecuencia: Mapped[str] = mapped_column(String(10))
    destinatarios: Mapped[list] = mapped_column(JSONB, default=list)  # ids de usuario o "rol:Nombre"
    proximo_envio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    activo: Mapped[bool] = mapped_column(default=True)
    creado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ------------------------------------------------------------------ exportación
def _numero(v):
    return float(v) if isinstance(v, Decimal) else v


def exportar_csv(r: ResultadoReporte) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([c.etiqueta for c in r.definicion.columnas])
    for f in r.filas:
        w.writerow([valor_json(f.get(c.clave)) for c in r.definicion.columnas])
    if r.totales:
        w.writerow([valor_json(r.totales.get(c.clave, "Total" if i == 0 else ""))
                    for i, c in enumerate(r.definicion.columnas)])
    return buf.getvalue().encode("utf-8-sig")  # BOM para que Excel respete acentos


def exportar_xlsx(r: ResultadoReporte) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = r.definicion.nombre[:31]
    ws.append([r.definicion.nombre])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([", ".join(f"{k}: {valor_json(v)}" for k, v in r.parametros.items())])
    ws.append([])
    ws.append([c.etiqueta for c in r.definicion.columnas])
    for celda in ws[4]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="1F4E79")
    for f in r.filas:
        ws.append([_numero(f.get(c.clave)) for c in r.definicion.columnas])
    if r.totales:
        ws.append([_numero(r.totales.get(c.clave, "Total" if i == 0 else None))
                   for i, c in enumerate(r.definicion.columnas)])
        for celda in ws[ws.max_row]:
            celda.font = Font(bold=True)
    for i, c in enumerate(r.definicion.columnas, start=1):
        if c.tipo == "dinero":
            for fila in ws.iter_rows(min_row=5, min_col=i, max_col=i):
                fila[0].number_format = '"$"#,##0.00'
        ws.column_dimensions[ws.cell(row=4, column=i).column_letter].width = max(12, len(c.etiqueta) + 4)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _fmt(v, tipo: str) -> str:
    if v is None:
        return ""
    if tipo == "dinero":
        return f"${Decimal(v):,.2f}"
    if tipo == "porcentaje":
        return f"{Decimal(v):.1f} %"
    if tipo == "cantidad":
        d = Decimal(v)
        return f"{d:,.0f}" if d == d.to_integral() else f"{d:,.3f}"
    if isinstance(v, (date, datetime)):
        return v.strftime("%d/%m/%Y")
    return str(v)


def exportar_pdf(r: ResultadoReporte) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(letter), title=r.definicion.nombre,
                            leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
    estilos = getSampleStyleSheet()
    partes = [
        Paragraph(f"TechSupply Solutions — {r.definicion.nombre}", estilos["Title"]),
        Paragraph(" · ".join(f"<b>{k}</b>: {valor_json(v)}" for k, v in r.parametros.items()) or "&nbsp;",
                  estilos["Normal"]),
        Paragraph(f"Generado: {r.generado_en.astimezone():%d/%m/%Y %H:%M}", estilos["Normal"]),
        Spacer(1, 12),
    ]
    datos = [[c.etiqueta for c in r.definicion.columnas]]
    datos += [[_fmt(f.get(c.clave), c.tipo) for c in r.definicion.columnas] for f in r.filas]
    if r.totales:
        datos.append([_fmt(r.totales.get(c.clave), c.tipo) if c.clave in r.totales else ("Total" if i == 0 else "")
                      for i, c in enumerate(r.definicion.columnas)])
    if len(datos) == 1:
        datos.append(["Sin resultados"] + [""] * (len(r.definicion.columnas) - 1))
    tabla = Table(datos, repeatRows=1)
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FA")]),
    ]
    for i, c in enumerate(r.definicion.columnas):
        if c.tipo in ("dinero", "cantidad", "entero", "porcentaje"):
            estilo.append(("ALIGN", (i, 1), (i, -1), "RIGHT"))
    if r.totales:
        estilo.append(("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"))
    tabla.setStyle(TableStyle(estilo))
    partes.append(tabla)
    doc.build(partes)
    return buf.getvalue()


EXPORTADORES: dict[str, Callable[[ResultadoReporte], bytes]] = {
    "csv": exportar_csv, "xlsx": exportar_xlsx, "pdf": exportar_pdf,
}


# ------------------------------------------------------------------ servicio
class IReportService(ABC):
    @abstractmethod
    def listar_reportes(self, usuario: Usuario) -> list[DefinicionReporte]: ...

    @abstractmethod
    def generar(self, db: Session, id_reporte: str, parametros: dict, formato: str = "json",
                filtros: list[Filtro] | None = None) -> ResultadoReporte | bytes: ...

    @abstractmethod
    def programar(self, db: Session, id_reporte: str, parametros: dict, frecuencia: str,
                  destinatarios: list, formato: str = "pdf", usuario: Usuario | None = None) -> ReporteProgramado: ...


def _convertir_parametro(p: Parametro, valor: Any) -> Any:
    if valor in (None, ""):
        return None
    try:
        if p.tipo == "fecha":
            return valor if isinstance(valor, date) else date.fromisoformat(str(valor)[:10])
        if p.tipo == "entero":
            return int(valor)
        if p.tipo == "decimal":
            return Decimal(str(valor))
    except (ValueError, ArithmeticError):
        raise ErrorValidacion(errores=[ErrorCampo(p.nombre, "PARAMETRO_INVALIDO", f"Valor no válido: {valor}.")])
    valor = str(valor)
    if p.opciones and valor not in p.opciones:
        raise ErrorValidacion(errores=[ErrorCampo(p.nombre, "PARAMETRO_INVALIDO",
                                                  f"Opciones válidas: {', '.join(p.opciones)}.")])
    return valor


class ReportService(IReportService):
    def __init__(self):
        self.definiciones: dict[str, DefinicionReporte] = {}
        self._ejecutor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="reportes")

    def registrar(self, definicion: DefinicionReporte) -> None:
        self.definiciones[definicion.id] = definicion

    def definicion(self, id_reporte: str) -> DefinicionReporte:
        if id_reporte not in self.definiciones:
            raise NoEncontrado(f"El reporte «{id_reporte}» no existe")
        return self.definiciones[id_reporte]

    def autorizado(self, usuario: Usuario, d: DefinicionReporte) -> bool:
        return any(auth_service.tiene_permiso(usuario, p) for p in d.permisos)

    def verificar_acceso(self, usuario: Usuario, id_reporte: str) -> DefinicionReporte:
        d = self.definicion(id_reporte)
        if not self.autorizado(usuario, d):
            raise SinPermiso("Su rol no está autorizado para este reporte")
        return d

    def listar_reportes(self, usuario):
        return [d for d in self.definiciones.values() if self.autorizado(usuario, d)]

    def resolver_parametros(self, d: DefinicionReporte, crudos: dict) -> dict:
        valores, errores = {}, []
        for p in d.parametros:
            v = _convertir_parametro(p, crudos.get(p.nombre))
            if v is None:
                v = p.valor_defecto()
            if v is None and p.obligatorio:
                errores.append(ErrorCampo(p.nombre, "OBLIGATORIO", f"El parámetro «{p.etiqueta}» es obligatorio."))
            valores[p.nombre] = v
        if errores:
            raise ErrorValidacion(errores=errores)
        return valores

    def ejecutar(self, db: Session, d: DefinicionReporte, parametros: dict,
                 filtros: list[Filtro] | None = None) -> ResultadoReporte:
        valores = self.resolver_parametros(d, parametros)
        sub = text(d.consulta).columns(*[column(c.clave, TIPOS_SQL.get(c.tipo, String())) for c in d.columnas]).subquery("r")
        busqueda = SearchService({c.clave: sub.c[c.clave] for c in d.columnas}, escalares=False)
        consulta = busqueda.aplicar_filtros(select(sub), filtros or [])
        if d.orden_defecto:
            desc = d.orden_defecto.startswith("-")
            col = sub.c[d.orden_defecto.lstrip("-")]
            consulta = consulta.order_by(col.desc() if desc else col.asc())
        filas = [dict(r._mapping) for r in db.execute(consulta, valores)]
        totales = {}
        for clave in d.totales:
            totales[clave] = sum((Decimal(str(f[clave])) for f in filas if f.get(clave) is not None), Decimal("0"))
        return ResultadoReporte(d, valores, filas, totales, datetime.now(timezone.utc))

    def generar(self, db, id_reporte, parametros, formato="json", filtros=None):
        if formato not in FORMATOS:
            raise ErrorValidacion(errores=[ErrorCampo("formato", "FORMATO_INVALIDO",
                                                      f"Formatos: {', '.join(FORMATOS)}.")])
        resultado = self.ejecutar(db, self.definicion(id_reporte), parametros, filtros)
        return resultado if formato == "json" else EXPORTADORES[formato](resultado)

    def nombre_archivo(self, id_reporte: str, formato: str) -> str:
        return f"{id_reporte}_{datetime.now():%Y%m%d_%H%M%S}.{formato}"

    # ---------------------------------------------------- segundo plano
    def _trabajo(self, id_reporte: str, parametros: dict, formato: str, filtros: list[Filtro] | None) -> bytes:
        with SessionLocal() as db:
            return self.generar(db, id_reporte, parametros, formato, filtros)

    def _guardar_archivo(self, archivo_id: int, contenido: bytes | None, error: str | None) -> None:
        with SessionLocal() as db:
            archivo = db.get(ArchivoReporte, archivo_id)
            if contenido is not None:
                settings.storage_dir.mkdir(parents=True, exist_ok=True)
                ruta = settings.storage_dir / f"{uuid.uuid4().hex}.{archivo.formato}"
                ruta.write_bytes(contenido)
                archivo.ruta, archivo.estado = str(ruta), "LISTO"
            else:
                archivo.estado, archivo.error = "ERROR", error
            archivo.terminado_en = datetime.now(timezone.utc)
            d = self.definiciones.get(archivo.reporte_id)
            if archivo.usuario_id:
                notificaciones.notificar(db, "reporte_listo", [archivo.usuario_id], {
                    "reporte": d.nombre if d else archivo.reporte_id,
                    "estado": "listo para descargar" if contenido is not None else f"con error: {error}",
                    "enlace": f"/reportes?archivo={archivo.id}",
                })
            db.commit()

    def generar_con_umbral(self, db: Session, usuario: Usuario, id_reporte: str, parametros: dict, formato: str,
                           filtros: list[Filtro] | None = None, umbral: float | None = None
                           ) -> tuple[bytes, None] | tuple[None, ArchivoReporte]:
        """Devuelve el archivo si está listo antes del umbral; si no, un ArchivoReporte PENDIENTE."""
        self.verificar_acceso(usuario, id_reporte)
        futuro: Future = self._ejecutor.submit(self._trabajo, id_reporte, parametros, formato, filtros)
        try:
            return futuro.result(timeout=settings.reporte_umbral_segundos if umbral is None else umbral), None
        except FuturoTimeout:
            archivo = ArchivoReporte(reporte_id=id_reporte, usuario_id=usuario.id, formato=formato,
                                     parametros={k: valor_json(v) for k, v in parametros.items()},
                                     nombre_archivo=self.nombre_archivo(id_reporte, formato))
            db.add(archivo)
            db.commit()

            def al_terminar(f: Future, archivo_id=archivo.id):
                exc = f.exception()
                self._guardar_archivo(archivo_id, None if exc else f.result(), str(exc) if exc else None)

            futuro.add_done_callback(al_terminar)
            return None, archivo

    # ---------------------------------------------------- programación
    def programar(self, db, id_reporte, parametros, frecuencia, destinatarios, formato="pdf", usuario=None):
        d = self.verificar_acceso(usuario, id_reporte) if usuario else self.definicion(id_reporte)
        if frecuencia not in FRECUENCIAS:
            raise ErrorValidacion(errores=[ErrorCampo("frecuencia", "FRECUENCIA_INVALIDA",
                                                      f"Opciones: {', '.join(FRECUENCIAS)}.")])
        if formato not in EXPORTADORES:
            raise ErrorValidacion(errores=[ErrorCampo("formato", "FORMATO_INVALIDO", "Use pdf, xlsx o csv.")])
        self.resolver_parametros(d, parametros)  # valida
        destinatarios = self.validar_destinatarios(db, destinatarios)
        prog = ReporteProgramado(reporte_id=id_reporte, parametros=parametros, formato=formato,
                                 frecuencia=frecuencia, destinatarios=destinatarios,
                                 proximo_envio=datetime.now(timezone.utc) + FRECUENCIAS[frecuencia],
                                 creado_por=usuario.id if usuario else None)
        db.add(prog)
        db.commit()
        return prog

    def validar_destinatarios(self, db: Session, destinatarios: list | None) -> list:
        """Acepta id de usuario (int), "usuario:<id>" o "rol:<Nombre>", y solo si existen y están activos."""
        validos, errores = [], []
        for i, d in enumerate(destinatarios or []):
            campo = f"destinatarios[{i}]"
            usuario_id = None
            if isinstance(d, int) and not isinstance(d, bool):
                usuario_id = d
            elif isinstance(d, str) and d.startswith("usuario:") and d[8:].isdigit():
                usuario_id = int(d[8:])
            elif isinstance(d, str) and d.startswith("rol:"):
                if db.scalar(select(Rol.id).where(Rol.nombre == d[4:], Rol.activo.is_(True))) is None:
                    errores.append(ErrorCampo(campo, "ROL_INEXISTENTE", f"El rol «{d[4:]}» no existe."))
                    continue
                validos.append(d)
                continue
            else:
                errores.append(ErrorCampo(campo, "DESTINATARIO_INVALIDO",
                                          'Use el id de un usuario, "usuario:<id>" o "rol:<Nombre>".'))
                continue
            u = db.get(Usuario, usuario_id)
            if u is None or not u.activo:
                errores.append(ErrorCampo(campo, "USUARIO_INEXISTENTE", f"El usuario {usuario_id} no existe."))
                continue
            validos.append(usuario_id)
        if errores:
            raise ErrorValidacion("Destinatarios no válidos", errores)
        return validos

    def ejecutar_programados(self, db: Session) -> int:
        """Ejecuta las programaciones vencidas.

        Cada programación corre dentro de su propio punto de guardado: si una falla, se registra
        el error y las demás continúan (una programación defectuosa no detiene la cola).
        """
        ahora = datetime.now(timezone.utc)
        pendientes = list(db.scalars(select(ReporteProgramado).where(
            ReporteProgramado.activo.is_(True), ReporteProgramado.proximo_envio <= ahora
        ).with_for_update(skip_locked=True)))
        for prog in pendientes:
            try:
                with db.begin_nested():
                    self._ejecutar_programado(db, prog, ahora)
            except Exception:
                log.exception("No se pudo ejecutar la programación %s", prog.id)
            while prog.proximo_envio <= ahora:
                prog.proximo_envio += FRECUENCIAS[prog.frecuencia]
        db.commit()
        return len(pendientes)

    def _ejecutar_programado(self, db: Session, prog: ReporteProgramado, ahora: datetime) -> None:
        d = self.definiciones.get(prog.reporte_id)
        ruta, estado, error = None, "LISTO", None
        try:
            with db.begin_nested():  # un error SQL del reporte no invalida el resto de la transacción
                contenido = self.generar(db, prog.reporte_id, prog.parametros, prog.formato)
            settings.storage_dir.mkdir(parents=True, exist_ok=True)
            ruta = settings.storage_dir / f"{uuid.uuid4().hex}.{prog.formato}"
            ruta.write_bytes(contenido)
        except Exception as exc:
            estado, error = "ERROR", str(exc)[:1000]

        # Solo reciben el reporte los destinatarios cuyo rol está autorizado para consultarlo.
        destinatarios = [u for u in notificaciones.resolver_destinatarios(db, prog.destinatarios)
                         if d is not None and self.autorizado(u, d)]
        # Cada destinatario recibe su propio registro (apunta al mismo archivo), de modo que lo ve
        # en su lista de reportes y puede descargarlo. El creador conserva el suyo.
        propietarios = list(dict.fromkeys([prog.creado_por, *(u.id for u in destinatarios)]))
        archivos = {}
        for usuario_id in propietarios:
            archivo = ArchivoReporte(reporte_id=prog.reporte_id, usuario_id=usuario_id, formato=prog.formato,
                                     parametros=prog.parametros, estado=estado, error=error,
                                     ruta=str(ruta) if ruta else None, terminado_en=ahora,
                                     nombre_archivo=self.nombre_archivo(prog.reporte_id, prog.formato))
            db.add(archivo)
            archivos[usuario_id] = archivo
        db.flush()
        for u in destinatarios:
            notificaciones.notificar(db, "reporte_listo", [u], {
                "reporte": d.nombre,
                "estado": "listo para descargar" if estado == "LISTO" else "con error",
                "enlace": f"/reportes?archivo={archivos[u.id].id}",
            })

reportes = ReportService()


def primer_dia_mes() -> date:
    return date.today().replace(day=1)


def hoy() -> date:
    return date.today()
