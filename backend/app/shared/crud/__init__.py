"""Componente CRUD (sección 9.9).

Flujo de crear o actualizar:
    Verificar permiso (Autenticación) → validar datos (Validación) → guardar (repositorio
    genérico) → registrar el cambio (Auditoría) → devolver el resultado.

Reglas: borrado lógico (campo `activo`), control optimista con campo `version`
(HTTP 409 si otro usuario cambió el registro) y cada operación es transaccional.
Cada módulo hereda `CrudService` y sobrescribe solo lo particular.
"""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from fastapi import APIRouter, Body, Depends, Response
from pydantic import BaseModel, create_model
from sqlalchemy import inspect, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.shared.audit import Accion, auditoria
from app.shared.auth import auth_service
from app.shared.auth.deps import usuario_actual
from app.shared.auth.models import Usuario
from app.shared.errores import Conflicto, NoEncontrado, SinPermiso
from app.shared.search import Filtro, Pagina, ParametrosBusqueda, SearchService, parametros_busqueda
from app.shared.serializacion import entidad_a_dict
from app.shared.validation import ContextoValidacion, IValidator, Validador

T = TypeVar("T")
ID = TypeVar("ID")


class ICrudService(ABC, Generic[T, ID]):
    @abstractmethod
    def crear(self, db: Session, datos: dict, usuario: Usuario | None = None) -> T: ...

    @abstractmethod
    def obtener_por_id(self, db: Session, id_: ID) -> T: ...

    @abstractmethod
    def listar(self, db: Session, params: ParametrosBusqueda) -> Pagina[T]: ...

    @abstractmethod
    def actualizar(self, db: Session, id_: ID, datos: dict, usuario: Usuario | None = None) -> T: ...

    @abstractmethod
    def eliminar(self, db: Session, id_: ID, usuario: Usuario | None = None) -> None: ...


class CrudService(ICrudService[T, int]):
    modelo: type
    recurso: str  # prefijo de permisos, p. ej. "inventario"
    validador: IValidator = Validador()
    busqueda: SearchService
    solo_activos_por_defecto: bool = True

    def __init__(self, modelo=None, recurso: str | None = None, validador: IValidator | None = None,
                 busqueda: SearchService | None = None):
        if modelo is not None:
            self.modelo = modelo
        if recurso is not None:
            self.recurso = recurso
        if validador is not None:
            self.validador = validador
        if busqueda is not None:
            self.busqueda = busqueda

    # ------------------------------------------------------------ extensión
    def antes_de_guardar(self, db: Session, datos: dict, entidad: T | None) -> dict:
        """Normaliza datos antes de validar y guardar (p. ej. SKU en mayúsculas)."""
        return datos

    def despues_de_guardar(self, db: Session, entidad: T, creado: bool) -> None:
        pass

    # ------------------------------------------------------------ utilidades
    def _verificar_permiso(self, usuario: Usuario | None, accion: str) -> None:
        if usuario is not None and not auth_service.tiene_permiso(usuario, f"{self.recurso}.{accion}"):
            raise SinPermiso(f"Se requiere el permiso: {self.recurso}.{accion}")

    def _validar(self, db: Session, datos: dict, id_actual: Any = None) -> None:
        self.validador.validar(datos, ContextoValidacion(db=db, id_actual=id_actual)).lanzar_si_invalido()

    # ------------------------------------------------------------ operaciones
    def crear(self, db, datos, usuario=None):
        self._verificar_permiso(usuario, "crear")
        datos = self.antes_de_guardar(db, dict(datos), None)
        self._validar(db, datos)
        entidad = self.modelo(**datos)
        db.add(entidad)
        db.flush()
        auditoria.registrar(db, Accion.CREAR, self.modelo.__name__, entidad.id, None, entidad_a_dict(entidad))
        self.despues_de_guardar(db, entidad, True)
        db.commit()
        db.refresh(entidad)
        return entidad

    def obtener_por_id(self, db, id_):
        entidad = db.get(self.modelo, id_)
        if entidad is None:
            raise NoEncontrado(f"{self.modelo.__name__} {id_} no existe")
        return entidad

    def listar(self, db, params):
        consulta = select(self.modelo)
        if self.solo_activos_por_defecto and not any(f.campo == "activo" for f in params.filtros):
            params = ParametrosBusqueda([*params.filtros, Filtro("activo", "eq", True)], params.orden,
                                        params.pagina, params.tamano, params.q)
        return self.busqueda.buscar(db, consulta, params)

    def actualizar(self, db, id_, datos, usuario=None):
        self._verificar_permiso(usuario, "editar")
        entidad = self.obtener_por_id(db, id_)
        anterior = entidad_a_dict(entidad)
        version_cliente = datos.pop("version", None)
        version = entidad.version if version_cliente is None else version_cliente
        if version != entidad.version:
            raise Conflicto("Otro usuario modificó este registro. Recargue los datos e intente de nuevo.")
        datos = self.antes_de_guardar(db, dict(datos), entidad)
        actuales = {c.key: getattr(entidad, c.key) for c in inspect(entidad).mapper.column_attrs}
        self._validar(db, {**actuales, **datos}, id_actual=id_)
        resultado = db.execute(
            update(self.modelo)
            .where(self.modelo.id == id_, self.modelo.version == version)
            .values(**datos, version=version + 1)
        )
        if resultado.rowcount != 1:  # alguien guardó entre la lectura y la escritura
            db.rollback()
            raise Conflicto("Otro usuario modificó este registro. Recargue los datos e intente de nuevo.")
        db.refresh(entidad)
        auditoria.registrar(db, Accion.ACTUALIZAR, self.modelo.__name__, id_, anterior, entidad_a_dict(entidad))
        self.despues_de_guardar(db, entidad, False)
        db.commit()
        return entidad

    def eliminar(self, db, id_, usuario=None):
        """Borrado lógico: conserva el registro y su historial."""
        self._verificar_permiso(usuario, "eliminar")
        entidad = self.obtener_por_id(db, id_)
        anterior = entidad_a_dict(entidad)
        db.execute(update(self.modelo).where(self.modelo.id == id_)
                   .values(activo=False, version=self.modelo.version + 1))
        db.refresh(entidad)
        auditoria.registrar(db, Accion.ELIMINAR, self.modelo.__name__, id_, anterior, entidad_a_dict(entidad))
        db.commit()


def crear_router_crud(servicio: CrudService, ruta: str, entrada: type[BaseModel], salida: type[BaseModel],
                      etiqueta: str, router: APIRouter | None = None) -> APIRouter:
    """Genera los endpoints REST estándar:

    POST /api/{recurso} · GET /api/{recurso}/{id} · GET /api/{recurso}?filtros
    PUT /api/{recurso}/{id} · DELETE /api/{recurso}/{id}
    """
    router = router or APIRouter(tags=[etiqueta])
    actualizar_modelo = create_model(f"{entrada.__name__}Actualizar", __base__=entrada, version=(int | None, None))

    def a_salida(e):
        return salida.model_validate(e)

    @router.post(ruta, response_model=salida, status_code=201, summary=f"Crear ({etiqueta})")
    def crear(datos: entrada = Body(...), db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
        return a_salida(servicio.crear(db, datos.model_dump(), usuario))

    @router.get(ruta, summary=f"Listar ({etiqueta})")
    def listar(params: ParametrosBusqueda = Depends(parametros_busqueda), db: Session = Depends(get_db),
               usuario: Usuario = Depends(usuario_actual)):
        servicio._verificar_permiso(usuario, "consultar")
        return servicio.listar(db, params).mapear(a_salida).a_dict()

    @router.get(ruta + "/{id_}", response_model=salida, summary=f"Obtener ({etiqueta})")
    def obtener(id_: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
        servicio._verificar_permiso(usuario, "consultar")
        return a_salida(servicio.obtener_por_id(db, id_))

    @router.put(ruta + "/{id_}", response_model=salida, summary=f"Actualizar ({etiqueta})")
    def actualizar(id_: int, datos: actualizar_modelo = Body(...), db: Session = Depends(get_db),
                   usuario: Usuario = Depends(usuario_actual)):
        return a_salida(servicio.actualizar(db, id_, datos.model_dump(), usuario))

    @router.delete(ruta + "/{id_}", status_code=204, summary=f"Eliminar ({etiqueta})")
    def eliminar(id_: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_actual)):
        servicio.eliminar(db, id_, usuario)
        return Response(status_code=204)

    return router
