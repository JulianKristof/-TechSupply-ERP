"""Administración de usuarios y roles, consulta de auditoría y notificaciones del usuario."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Response
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.shared.audit import CAMPOS_FILTRO, RegistroAuditoria, auditoria
from app.shared.auth import hash_contrasena, validar_politica_contrasena
from app.shared.auth.deps import requiere, usuario_actual
from app.shared.auth.models import Rol, Sesion, Usuario
from app.shared.crud import CrudService, crear_router_crud
from app.shared.esquemas import Entrada, Salida, SalidaCatalogo
from app.shared.notifications import notificaciones
from app.shared.search import ParametrosBusqueda, SearchService, parametros_busqueda
from app.shared.validation import Correo, Longitud, Obligatorio, Patron, ReglaFuncion, Unico, Validador

router = APIRouter(tags=["Seguridad"])


def _rol_valido(obj, ctx):
    rol = ctx.db.get(Rol, obj.get("rol_id")) if obj.get("rol_id") else None
    if rol is None or not rol.activo:
        return [("rol_id", "NO_EXISTE", "El rol no existe.")]


class UsuarioService(CrudService):
    modelo = Usuario
    recurso = "usuarios"
    validador = Validador(Obligatorio("usuario", "nombre", "correo", "rol_id"),
                          Patron("usuario", r"[a-z0-9._-]{3,40}", "USUARIO_FORMATO",
                                 "Use minúsculas, números, punto, guion o guion bajo (3 a 40)."),
                          Unico(Usuario, "usuario", "USUARIO_DUPLICADO", "El nombre de usuario ya existe."),
                          Longitud("nombre", 3, 120), Correo("correo"), ReglaFuncion(_rol_valido))
    busqueda = SearchService.para_modelo(Usuario, ["id", "usuario", "nombre", "correo", "rol_id", "activo",
                                                   "ultimo_acceso"], campos_texto=["usuario", "nombre", "correo"],
                                         orden_defecto="usuario")

    def antes_de_guardar(self, db, datos, entidad):
        if datos.get("usuario"):
            datos["usuario"] = datos["usuario"].strip().lower()
        contrasena = datos.pop("contrasena", None)
        if entidad is None or contrasena:
            validar_politica_contrasena(contrasena or "", "contrasena")
            datos["password_hash"] = hash_contrasena(contrasena)
        if entidad is not None and datos.pop("desbloquear", False):
            datos["bloqueado_hasta"], datos["intentos_fallidos"] = None, 0
        datos.pop("desbloquear", None)
        return datos

    def despues_de_guardar(self, db, entidad, creado):
        if not entidad.activo:  # un usuario desactivado pierde sus sesiones
            for s in db.scalars(select(Sesion).where(Sesion.usuario_id == entidad.id, Sesion.cerrada_en.is_(None))):
                s.cerrada_en, s.motivo_cierre = datetime.now().astimezone(), "DESACTIVADO"

    def eliminar(self, db, id_, usuario=None):
        super().eliminar(db, id_, usuario)
        self.despues_de_guardar(db, self.obtener_por_id(db, id_), False)
        db.commit()


class UsuarioEntrada(Entrada):
    usuario: str = Field(max_length=40)
    nombre: str = Field(max_length=120)
    correo: str = Field(max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    rol_id: int
    contrasena: str | None = Field(default=None, max_length=200)
    recibir_email: bool = True
    recibir_sms: bool = False
    activo: bool = True
    desbloquear: bool = False


class UsuarioSalida(SalidaCatalogo):
    usuario: str
    nombre: str
    correo: str
    telefono: str | None
    rol_id: int
    recibir_email: bool
    recibir_sms: bool
    bloqueado_hasta: datetime | None
    ultimo_acceso: datetime | None


crear_router_crud(UsuarioService(), "/api/usuarios", UsuarioEntrada, UsuarioSalida, "Seguridad", router)


class RolSalida(Salida):
    id: int
    nombre: str
    descripcion: str
    permisos: list[str]


@router.get("/api/roles", response_model=list[RolSalida])
def listar_roles(db: Session = Depends(get_db), _: Usuario = Depends(usuario_actual)):
    return [RolSalida(id=r.id, nombre=r.nombre, descripcion=r.descripcion, permisos=sorted(r.codigos_permiso))
            for r in db.scalars(select(Rol).where(Rol.activo.is_(True)).order_by(Rol.nombre))]


# ------------------------------------------------------------------ auditoría
BUSQUEDA_AUDITORIA = SearchService.para_modelo(RegistroAuditoria, sorted(CAMPOS_FILTRO | {"id"}),
                                               campos_texto=["usuario_nombre", "entidad", "id_entidad"],
                                               orden_defecto="-id")


def auditoria_salida(r: RegistroAuditoria) -> dict:
    return {"id": r.id, "fecha": r.fecha, "usuario_id": r.usuario_id, "usuario": r.usuario_nombre, "ip": r.ip,
            "accion": r.accion, "entidad": r.entidad, "id_entidad": r.id_entidad,
            "valor_anterior": r.valor_anterior, "valor_nuevo": r.valor_nuevo}


@router.get("/api/auditoria", tags=["Auditoría"], summary="Consultar la bitácora (Administrador y Contador)")
def buscar_auditoria(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
                     _: Usuario = Depends(requiere("auditoria.consultar"))):
    return BUSQUEDA_AUDITORIA.buscar(db, select(RegistroAuditoria), params).mapear(auditoria_salida).a_dict()


@router.get("/api/auditoria/{entidad}/{id_entidad}", tags=["Auditoría"], summary="Historial de un registro")
def historial(entidad: str, id_entidad: str, db: Session = Depends(get_db),
              _: Usuario = Depends(requiere("auditoria.consultar"))):
    return [auditoria_salida(r) for r in auditoria.consultar_historial(db, entidad, id_entidad)]


# ------------------------------------------------------------------ notificaciones
@router.get("/api/notificaciones", tags=["Notificaciones"])
def mis_notificaciones(solo_no_leidas: bool = False, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(usuario_actual)):
    lista = (notificaciones.listar_no_leidas(db, usuario.id) if solo_no_leidas
             else notificaciones.listar(db, usuario.id))
    return [{"id": n.id, "evento": n.evento, "titulo": n.titulo, "mensaje": n.mensaje, "enlace": n.enlace,
             "leida": n.leida, "creada_en": n.creada_en} for n in lista]


@router.get("/api/notificaciones/contador", tags=["Notificaciones"])
def contador(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    return {"no_leidas": len(notificaciones.listar_no_leidas(db, usuario.id))}


@router.post("/api/notificaciones/{notificacion_id}/leida", status_code=204, tags=["Notificaciones"])
def marcar_leida(notificacion_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    notificaciones.marcar_leida(db, notificacion_id, usuario.id)
    db.commit()
    return Response(status_code=204)


@router.post("/api/notificaciones/leidas", status_code=204, tags=["Notificaciones"])
def marcar_todas(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
    notificaciones.marcar_todas_leidas(db, usuario.id)
    db.commit()
    return Response(status_code=204)
