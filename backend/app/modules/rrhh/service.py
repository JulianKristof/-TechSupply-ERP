"""Servicios de Recursos Humanos: EmpleadoService, AsistenciaService, VacacionesService, NominaService."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.contabilidad.service import Asiento, Cuentas, polizas, redondear
from app.modules.rrhh.models import Asistencia, DetalleNomina, Empleado, Nomina, SolicitudVacaciones
from app.shared.audit import Accion, auditoria
from app.shared.contexto import contexto_actual
from app.shared.crud import CrudService
from app.shared.errores import Conflicto, ErrorCampo, ErrorValidacion, NoEncontrado
from app.shared.notifications import notificaciones
from app.shared.search import SearchService
from app.shared.serializacion import entidad_a_dict
from app.shared.validation import (ContextoValidacion, Correo, FechasOrdenadas, Longitud, Obligatorio, Rango,
                                   ReglaFuncion, Rfc, Unico, Validador)


class EmpleadoService(CrudService):
    modelo = Empleado
    recurso = "rrhh"
    validador = Validador(
        Obligatorio("numero", "nombre", "rfc", "departamento", "puesto", "salario_mensual", "fecha_ingreso"),
        Unico(Empleado, "numero", "NUMERO_DUPLICADO", "Ya existe un empleado con este número."),
        Rfc("rfc"), Correo("correo"), Longitud("nombre", 3, 150), Rango("salario_mensual", minimo=Decimal("0"),
                                                                        exclusivo_min=True),
    )
    busqueda = SearchService.para_modelo(Empleado, ["id", "numero", "nombre", "departamento", "puesto", "sede",
                                                    "fecha_ingreso", "activo"],
                                         campos_texto=["numero", "nombre", "departamento", "puesto"],
                                         orden_defecto="numero")

    def antes_de_guardar(self, db, datos, entidad):
        if datos.get("rfc"):
            datos["rfc"] = datos["rfc"].strip().upper()
        return datos


empleados = EmpleadoService()


def _empleado(db: Session, empleado_id: int) -> Empleado:
    e = db.get(Empleado, empleado_id)
    if e is None or not e.activo:
        raise NoEncontrado("El empleado no existe o está inactivo")
    return e


# ------------------------------------------------------------------ asistencia
class AsistenciaService:
    def registrar(self, db: Session, empleado_id: int, tipo: str, momento: datetime | None = None,
                  observaciones: str | None = None) -> Asistencia:
        """Registra entrada o salida del día."""
        _empleado(db, empleado_id)
        momento = momento or datetime.now()
        db.execute(insert(Asistencia).values(empleado_id=empleado_id, fecha=momento.date())
                   .on_conflict_do_nothing(constraint="uq_asistencia_dia"))
        a = db.scalar(select(Asistencia).where(Asistencia.empleado_id == empleado_id,
                                               Asistencia.fecha == momento.date()).with_for_update(of=Asistencia))
        hora = momento.time().replace(microsecond=0)
        if tipo == "ENTRADA":
            if a.hora_entrada:
                raise Conflicto("La entrada de hoy ya fue registrada.")
            a.hora_entrada = hora
        elif tipo == "SALIDA":
            if not a.hora_entrada:
                raise ErrorValidacion(errores=[ErrorCampo("tipo", "SIN_ENTRADA", "Primero registre la entrada.")])
            if a.hora_salida:
                raise Conflicto("La salida de hoy ya fue registrada.")
            if hora < a.hora_entrada:
                raise ErrorValidacion(errores=[ErrorCampo("tipo", "HORA_INVALIDA",
                                                          "La salida no puede ser anterior a la entrada.")])
            a.hora_salida = hora
        else:
            raise ErrorValidacion(errores=[ErrorCampo("tipo", "TIPO_INVALIDO", "Use ENTRADA o SALIDA.")])
        if observaciones:
            a.observaciones = observaciones[:200]
        auditoria.registrar(db, Accion.OPERACION, "Asistencia", a.id, None, entidad_a_dict(a))
        db.commit()
        return a


# ------------------------------------------------------------------ vacaciones
def dias_vacaciones_por_ley(anios_servicio: int) -> int:
    """Días de vacaciones por año de servicio (Ley Federal del Trabajo, reforma 2023)."""
    if anios_servicio < 1:
        return 0
    if anios_servicio <= 5:
        return 10 + 2 * anios_servicio  # 12, 14, 16, 18, 20
    return 20 + 2 * ((anios_servicio - 1) // 5)  # 6-10: 22, 11-15: 24, ...


def anios_cumplidos(desde: date, hasta: date) -> int:
    return hasta.year - desde.year - ((hasta.month, hasta.day) < (desde.month, desde.day))


def ultimo_aniversario(ingreso: date, hoy: date) -> date:
    anios = anios_cumplidos(ingreso, hoy)
    try:
        return ingreso.replace(year=ingreso.year + anios)
    except ValueError:  # 29 de febrero
        return ingreso.replace(year=ingreso.year + anios, day=28)


def dias_habiles(inicio: date, fin: date) -> int:
    """Lunes a viernes entre dos fechas, inclusive."""
    return sum(1 for i in range((fin - inicio).days + 1) if (inicio + timedelta(days=i)).weekday() < 5)


class VacacionesService:
    def saldo(self, db: Session, empleado: Empleado, hoy: date | None = None) -> dict:
        hoy = hoy or date.today()
        anios = anios_cumplidos(empleado.fecha_ingreso, hoy)
        derecho = dias_vacaciones_por_ley(anios)
        desde = ultimo_aniversario(empleado.fecha_ingreso, hoy)
        tomados = db.scalar(select(func.coalesce(func.sum(SolicitudVacaciones.dias), 0)).where(
            SolicitudVacaciones.empleado_id == empleado.id,
            SolicitudVacaciones.estado.in_(("APROBADA", "PENDIENTE")),
            SolicitudVacaciones.fecha_inicio >= desde)) or 0
        return {"anios_servicio": anios, "dias_derecho": derecho, "dias_comprometidos": int(tomados),
                "dias_disponibles": max(derecho - int(tomados), 0), "periodo_desde": desde}

    def solicitar(self, db: Session, empleado_id: int, inicio: date, fin: date, comentario: str | None = None
                  ) -> SolicitudVacaciones:
        empleado = _empleado(db, empleado_id)
        # Bloquea al empleado para serializar sus solicitudes simultáneas.
        db.scalar(select(Empleado).where(Empleado.id == empleado.id).with_for_update(of=Empleado))

        def reglas(obj, ctx: ContextoValidacion):
            errores = []
            if inicio < date.today():
                errores.append(("fecha_inicio", "FECHA_PASADA", "Las vacaciones no pueden iniciar en el pasado."))
            dias = dias_habiles(inicio, fin) if fin >= inicio else 0
            if fin >= inicio and dias == 0:
                errores.append(("fecha_fin", "SIN_DIAS_HABILES", "El periodo no incluye días hábiles."))
            traslape = ctx.db.scalar(select(SolicitudVacaciones.id).where(
                SolicitudVacaciones.empleado_id == empleado_id,
                SolicitudVacaciones.estado.in_(("APROBADA", "PENDIENTE")),
                SolicitudVacaciones.fecha_inicio <= fin, SolicitudVacaciones.fecha_fin >= inicio).limit(1))
            if traslape:
                errores.append(("fecha_inicio", "TRASLAPE", "El periodo se traslapa con otra solicitud."))
            disponibles = self.saldo(ctx.db, empleado)["dias_disponibles"]
            if dias > disponibles:
                errores.append(("fecha_fin", "DIAS_INSUFICIENTES",
                                f"Solicita {dias} días hábiles y tiene {disponibles} disponibles."))
            return errores

        Validador(FechasOrdenadas("fecha_inicio", "fecha_fin"), ReglaFuncion(reglas)).validar(
            {"fecha_inicio": inicio, "fecha_fin": fin}, ContextoValidacion(db=db)).lanzar_si_invalido()
        s = SolicitudVacaciones(empleado_id=empleado_id, fecha_inicio=inicio, fecha_fin=fin,
                                dias=dias_habiles(inicio, fin), comentario=comentario)
        db.add(s)
        db.flush()
        auditoria.registrar(db, Accion.CREAR, "SolicitudVacaciones", s.id, None, entidad_a_dict(s))
        notificaciones.notificar(db, "solicitud_vacaciones", ["rol:RRHH"], {
            "empleado": empleado.nombre, "inicio": inicio.strftime("%d/%m/%Y"), "fin": fin.strftime("%d/%m/%Y"),
            "dias": s.dias, "enlace": "/rrhh/vacaciones"})
        db.commit()
        return s

    def resolver(self, db: Session, solicitud_id: int, aprobar: bool, comentario: str | None = None
                 ) -> SolicitudVacaciones:
        s = db.scalar(select(SolicitudVacaciones).where(SolicitudVacaciones.id == solicitud_id)
                      .with_for_update(of=SolicitudVacaciones))
        if s is None:
            raise NoEncontrado("La solicitud no existe")
        if s.estado != "PENDIENTE":
            raise Conflicto("La solicitud ya fue resuelta.")
        anterior = entidad_a_dict(s)
        s.estado = "APROBADA" if aprobar else "RECHAZADA"
        s.resuelto_por = contexto_actual().usuario_id
        if comentario:
            s.comentario = comentario[:300]
        auditoria.registrar(db, Accion.ACTUALIZAR, "SolicitudVacaciones", s.id, anterior, entidad_a_dict(s))
        if s.empleado.usuario_id:
            notificaciones.notificar(db, "vacaciones_resueltas", [s.empleado.usuario_id], {
                "estado": s.estado.lower(), "inicio": s.fecha_inicio.strftime("%d/%m/%Y"),
                "fin": s.fecha_fin.strftime("%d/%m/%Y"), "enlace": "/rrhh/vacaciones"})
        db.commit()
        return s


# ------------------------------------------------------------------ nómina
class NominaService:
    """Nómina simplificada: salario diario = mensual / 30; opcionalmente descuenta faltas.

    No calcula ISR ni cuotas IMSS (fuera del alcance acordado del prototipo).
    """

    def faltas(self, db: Session, empleado_id: int, inicio: date, fin: date) -> int:
        asistidos = set(db.scalars(select(Asistencia.fecha).where(
            Asistencia.empleado_id == empleado_id, Asistencia.fecha.between(inicio, fin),
            Asistencia.hora_entrada.is_not(None))))
        vacaciones = db.scalars(select(SolicitudVacaciones).where(
            SolicitudVacaciones.empleado_id == empleado_id, SolicitudVacaciones.estado == "APROBADA",
            SolicitudVacaciones.fecha_inicio <= fin, SolicitudVacaciones.fecha_fin >= inicio)).all()
        con_permiso = {v.fecha_inicio + timedelta(days=i) for v in vacaciones
                       for i in range((v.fecha_fin - v.fecha_inicio).days + 1)}
        faltas = 0
        dia = inicio
        while dia <= min(fin, date.today()):
            if dia.weekday() < 5 and dia not in asistidos and dia not in con_permiso:
                faltas += 1
            dia += timedelta(days=1)
        return faltas

    def generar(self, db: Session, inicio: date, fin: date, fecha_pago: date, descontar_faltas: bool = False
                ) -> Nomina:
        Validador(FechasOrdenadas("inicio", "fin")).validar({"inicio": inicio, "fin": fin}).lanzar_si_invalido()
        if db.scalar(select(Nomina.id).where(Nomina.periodo_inicio == inicio, Nomina.periodo_fin == fin)):
            raise Conflicto("Ya existe una nómina para ese periodo.")
        dias = (fin - inicio).days + 1
        nomina = Nomina(periodo_inicio=inicio, periodo_fin=fin, fecha_pago=fecha_pago, total=Decimal("0"))
        total = Decimal("0")
        for e in db.scalars(select(Empleado).where(Empleado.activo.is_(True), Empleado.fecha_ingreso <= fin)
                            .order_by(Empleado.numero)):
            dias_emp = (fin - max(inicio, e.fecha_ingreso)).days + 1
            diario = redondear(e.salario_mensual / Decimal(30))
            percepciones = redondear(diario * min(dias_emp, dias))
            faltas = self.faltas(db, e.id, max(inicio, e.fecha_ingreso), fin) if descontar_faltas else 0
            deducciones = redondear(diario * faltas)
            neto = max(percepciones - deducciones, Decimal("0"))
            total += neto
            nomina.detalles.append(DetalleNomina(empleado_id=e.id, dias_pagados=min(dias_emp, dias),
                                                 salario_diario=diario, faltas=faltas, percepciones=percepciones,
                                                 deducciones=deducciones, neto=neto))
        if not nomina.detalles:
            raise ErrorValidacion(errores=[ErrorCampo("inicio", "SIN_EMPLEADOS", "No hay empleados activos.")])
        nomina.total = total
        db.add(nomina)
        db.flush()
        nomina.folio = f"NOM-{nomina.id:05d}"
        # Integración con Contabilidad: gasto de sueldos contra bancos.
        p = polizas.registrar(db, "EGRESO", f"Nómina {nomina.folio} {inicio:%d/%m/%Y}–{fin:%d/%m/%Y}", [
            Asiento(Cuentas.SUELDOS, cargo=total), Asiento(Cuentas.BANCOS, abono=total)], "Nomina", nomina.id,
            fecha_pago)
        nomina.poliza_id = p.id
        auditoria.registrar(db, Accion.CREAR, "Nomina", nomina.id, None, entidad_a_dict(nomina))
        db.commit()
        return nomina


asistencias = AsistenciaService()
vacaciones = VacacionesService()
nominas = NominaService()

BUSQUEDA_ASISTENCIA = SearchService.para_modelo(Asistencia, ["id", "empleado_id", "fecha"], orden_defecto="-fecha",
                                                empleado=Empleado.nombre)
BUSQUEDA_VACACIONES = SearchService.para_modelo(SolicitudVacaciones, ["id", "empleado_id", "estado", "fecha_inicio",
                                                                      "fecha_fin"], orden_defecto="-id",
                                                empleado=Empleado.nombre)
BUSQUEDA_NOMINAS = SearchService.para_modelo(Nomina, ["id", "folio", "periodo_inicio", "periodo_fin", "total"],
                                             orden_defecto="-periodo_inicio")
