"""Servicios de Inventario: ProductoService (CRUD), AlmacenService (CRUD) y ExistenciaService.

ExistenciaService es la única puerta para cambiar existencias. Compras y Ventas lo usan
(nunca escriben en las tablas de inventario directamente). Las existencias se leen con
bloqueo de fila (SELECT … FOR UPDATE) dentro de la transacción del llamador, de modo que
dos operaciones sobre el mismo stock se ejecutan una después de la otra (sección 7.2).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.modules.contabilidad.service import Asiento, Cuentas, polizas, redondear
from app.modules.inventario.models import Almacen, Existencia, MovimientoInventario, Producto
from app.shared.audit import Accion, auditoria
from app.shared.contexto import contexto_actual
from app.shared.crud import CrudService
from app.shared.errores import ErrorCampo, ErrorValidacion, NoEncontrado
from app.shared.notifications import notificaciones
from app.shared.search import SearchService
from app.shared.validation import Longitud, Obligatorio, Patron, Rango, Unico, Validador

TIPOS_MOVIMIENTO = {"ENTRADA", "SALIDA", "AJUSTE"}


# ------------------------------------------------------------------ catálogos (CRUD)
class ProductoService(CrudService):
    modelo = Producto
    recurso = "inventario"
    validador = Validador(
        Obligatorio("sku", "nombre", "categoria", "precio_venta"),
        Patron("sku", r"[A-Z0-9][A-Z0-9\-]{2,39}", "SKU_FORMATO",
               "El SKU usa mayúsculas, números y guiones (3 a 40 caracteres)."),
        Unico(Producto, "sku", "SKU_DUPLICADO", "Ya existe un producto con este SKU."),
        Longitud("nombre", 3, 150),
        Rango("precio_venta", minimo=Decimal("0")),
        Rango("stock_minimo", minimo=Decimal("0")),
    )
    busqueda = SearchService.para_modelo(
        Producto, ["id", "sku", "nombre", "categoria", "precio_venta", "stock_minimo", "proveedor_id", "activo",
                   "creado_en"], campos_texto=["sku", "nombre", "categoria"], orden_defecto="sku")

    def antes_de_guardar(self, db, datos, entidad):
        if datos.get("sku"):
            datos["sku"] = datos["sku"].strip().upper()  # verificación de SKU único sin importar mayúsculas
        return datos


class AlmacenService(CrudService):
    modelo = Almacen
    recurso = "inventario"
    validador = Validador(Obligatorio("codigo", "nombre", "sede"), Longitud("codigo", 2, 20),
                          Unico(Almacen, "codigo", "CODIGO_DUPLICADO", "Ya existe un almacén con este código."))
    busqueda = SearchService.para_modelo(Almacen, ["id", "codigo", "nombre", "sede", "activo"],
                                         campos_texto=["codigo", "nombre", "sede"], orden_defecto="codigo")

    def antes_de_guardar(self, db, datos, entidad):
        if datos.get("codigo"):
            datos["codigo"] = datos["codigo"].strip().upper()
        return datos


productos = ProductoService()
almacenes = AlmacenService()


# ------------------------------------------------------------------ existencias
@dataclass
class ResultadoMovimiento:
    movimiento: MovimientoInventario
    existencia: Existencia
    bajo_minimo: bool


class ExistenciaService:
    def bloquear(self, db: Session, pares: list[tuple[int, int]]) -> dict[tuple[int, int], Existencia]:
        """Bloquea (FOR UPDATE) las existencias de los pares (producto, almacén), creando las que falten.

        Se bloquean en orden de producto y almacén para evitar interbloqueos entre transacciones.
        """
        pares = sorted(set(pares))
        if not pares:
            return {}
        db.execute(insert(Existencia).values([{"producto_id": p, "almacen_id": a, "cantidad": 0} for p, a in pares])
                   .on_conflict_do_nothing(constraint="uq_existencia_producto_almacen"))
        filas = {}
        for p, a in pares:
            e = db.scalar(select(Existencia).where(Existencia.producto_id == p, Existencia.almacen_id == a)
                          .with_for_update(of=Existencia).execution_options(populate_existing=True))
            filas[(p, a)] = e
        return filas

    def registrar_movimiento(self, db: Session, existencia: Existencia, tipo: str, cantidad: Decimal, motivo: str,
                             referencia_tipo: str | None = None, referencia_id: int | None = None,
                             costo_unitario: Decimal | None = None) -> ResultadoMovimiento:
        """Aplica un movimiento sobre una existencia YA bloqueada. `cantidad` lleva signo."""
        cantidad = Decimal(cantidad)
        anterior = existencia.cantidad
        nueva = anterior + cantidad
        if nueva < 0:
            raise ErrorValidacion("Existencia insuficiente", [ErrorCampo(
                "cantidad", "EXISTENCIA_INSUFICIENTE",
                f"Existencia insuficiente de {existencia.producto.sku} en {existencia.almacen.codigo}: "
                f"disponible {existencia.cantidad.normalize():f}, solicitado {abs(cantidad).normalize():f}.")])
        producto = existencia.producto
        if costo_unitario is not None and cantidad > 0 and tipo == "ENTRADA":
            self._actualizar_costo_promedio(db, producto, cantidad, Decimal(costo_unitario))
        costo = Decimal(costo_unitario) if costo_unitario is not None else producto.costo_promedio
        existencia.cantidad = nueva
        mov = MovimientoInventario(producto_id=producto.id, almacen_id=existencia.almacen_id, tipo=tipo,
                                   cantidad=cantidad, costo_unitario=costo, existencia_resultante=nueva,
                                   motivo=motivo[:200], referencia_tipo=referencia_tipo, referencia_id=referencia_id,
                                   usuario_id=contexto_actual().usuario_id)
        db.add(mov)
        db.flush()
        # Se avisa solo cuando la existencia cruza el mínimo (evita repetir la alerta en cada venta).
        bajo = cantidad < 0 and producto.stock_minimo > 0 and nueva <= producto.stock_minimo < anterior
        if bajo:
            notificaciones.notificar(db, "stock_bajo", ["rol:Almacen", "rol:Compras"], {
                "sku": producto.sku, "producto": producto.nombre, "almacen": existencia.almacen.nombre,
                "existencia": f"{nueva.normalize():f}", "minimo": f"{producto.stock_minimo.normalize():f}",
                "enlace": "/inventario/existencias?bajo_minimo=1"})
        return ResultadoMovimiento(mov, existencia, bajo)

    def _actualizar_costo_promedio(self, db: Session, producto: Producto, cantidad: Decimal, costo: Decimal) -> None:
        """Costo promedio ponderado sobre la existencia total de todos los almacenes."""
        db.scalar(select(Producto).where(Producto.id == producto.id).with_for_update(of=Producto)
                  .execution_options(populate_existing=True))
        total = db.scalar(select(func.coalesce(func.sum(Existencia.cantidad), 0))
                          .where(Existencia.producto_id == producto.id)) or Decimal("0")
        total = Decimal(total)
        if total + cantidad > 0:
            producto.costo_promedio = ((total * producto.costo_promedio + cantidad * costo) / (total + cantidad)
                                       ).quantize(Decimal("0.0001"))

    # ------------------------------------------------------------ movimientos manuales
    def movimiento_manual(self, db: Session, producto_id: int, almacen_id: int, tipo: str,
                          cantidad: Decimal | None, motivo: str, cantidad_contada: Decimal | None = None
                          ) -> ResultadoMovimiento:
        """Entrada, salida o ajuste capturado por Almacén (con su póliza de ajuste)."""
        errores = []
        if tipo not in TIPOS_MOVIMIENTO:
            errores.append(ErrorCampo("tipo", "TIPO_INVALIDO", "Tipos: ENTRADA, SALIDA, AJUSTE."))
        if not motivo or len(motivo.strip()) < 3:
            errores.append(ErrorCampo("motivo", "OBLIGATORIO", "Indique el motivo del movimiento."))
        if tipo == "AJUSTE":
            if cantidad_contada is None or cantidad_contada < 0:
                errores.append(ErrorCampo("cantidad_contada", "OBLIGATORIO",
                                          "Para un ajuste indique la cantidad contada (≥ 0)."))
        elif cantidad is None or cantidad <= 0:
            errores.append(ErrorCampo("cantidad", "RANGO_MINIMO", "La cantidad debe ser mayor que cero."))
        producto = db.get(Producto, producto_id)
        almacen = db.get(Almacen, almacen_id)
        if producto is None or not producto.activo:
            errores.append(ErrorCampo("producto_id", "NO_EXISTE", "El producto no existe o está inactivo."))
        if almacen is None or not almacen.activo:
            errores.append(ErrorCampo("almacen_id", "NO_EXISTE", "El almacén no existe o está inactivo."))
        if errores:
            raise ErrorValidacion(errores=errores)

        existencia = self.bloquear(db, [(producto_id, almacen_id)])[(producto_id, almacen_id)]
        if tipo == "AJUSTE":
            delta = Decimal(cantidad_contada) - existencia.cantidad
            if delta == 0:
                raise ErrorValidacion(errores=[ErrorCampo("cantidad_contada", "SIN_DIFERENCIA",
                                                          "El conteo coincide con la existencia; no hay ajuste.")])
        else:
            delta = Decimal(cantidad) if tipo == "ENTRADA" else -Decimal(cantidad)
        r = self.registrar_movimiento(db, existencia, tipo, delta, motivo, "Manual", None)
        valor = redondear(abs(delta) * producto.costo_promedio)
        if valor > 0:
            if delta > 0:
                asientos = [Asiento(Cuentas.INVENTARIO, cargo=valor), Asiento(Cuentas.AJUSTES_INVENTARIO, abono=valor)]
            else:
                asientos = [Asiento(Cuentas.AJUSTES_INVENTARIO, cargo=valor), Asiento(Cuentas.INVENTARIO, abono=valor)]
            polizas.registrar(db, "DIARIO", f"{tipo.capitalize()} de inventario {producto.sku}: {motivo}", asientos,
                              "MovimientoInventario", r.movimiento.id)
        auditoria.registrar(db, Accion.OPERACION, "MovimientoInventario", r.movimiento.id, None,
                            {"tipo": tipo, "sku": producto.sku, "almacen": almacen.codigo,
                             "cantidad": str(delta), "existencia": str(r.existencia.cantidad), "motivo": motivo})
        db.commit()
        return r

    # ------------------------------------------------------------ consultas
    def disponibilidad(self, db: Session, producto_id: int) -> dict:
        producto = db.get(Producto, producto_id)
        if producto is None:
            raise NoEncontrado("El producto no existe")
        filas = db.execute(
            select(Almacen.id, Almacen.codigo, Almacen.nombre, func.coalesce(Existencia.cantidad, 0))
            .outerjoin(Existencia, (Existencia.almacen_id == Almacen.id) & (Existencia.producto_id == producto_id))
            .where(Almacen.activo.is_(True)).order_by(Almacen.codigo)
        ).all()
        por_almacen = [{"almacen_id": a, "codigo": c, "almacen": n, "cantidad": q} for a, c, n, q in filas]
        return {"producto_id": producto.id, "sku": producto.sku, "nombre": producto.nombre,
                "precio_venta": producto.precio_venta, "stock_minimo": producto.stock_minimo,
                "total": sum((Decimal(x["cantidad"]) for x in por_almacen), Decimal("0")),
                "por_almacen": por_almacen}


existencias = ExistenciaService()

BUSQUEDA_EXISTENCIAS = SearchService({
    "producto_id": Existencia.producto_id, "almacen_id": Existencia.almacen_id, "cantidad": Existencia.cantidad,
    "sku": Producto.sku, "nombre": Producto.nombre, "categoria": Producto.categoria,
    "stock_minimo": Producto.stock_minimo, "almacen": Almacen.codigo,
}, campos_texto=["sku", "nombre"], orden_defecto=[])

BUSQUEDA_MOVIMIENTOS = SearchService.para_modelo(
    MovimientoInventario, ["id", "fecha", "producto_id", "almacen_id", "tipo", "referencia_tipo", "referencia_id",
                           "usuario_id", "cantidad"], orden_defecto="-fecha",
    sku=Producto.sku)
