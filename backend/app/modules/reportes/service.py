"""IndicadorService: panel de indicadores para la gerencia (lectura de todos los módulos)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


def _uno(db: Session, sql: str, params: dict) -> dict:
    return dict(db.execute(text(sql), params).mappings().one())


def _varios(db: Session, sql: str, params: dict) -> list[dict]:
    return [dict(r) for r in db.execute(text(sql), params).mappings()]


FILTRO_ALMACEN = "(CAST(:almacen_id AS INTEGER) IS NULL OR ov.almacen_id = :almacen_id)"


class IndicadorService:
    def panel(self, db: Session, inicio: date, fin: date, almacen_id: int | None = None) -> dict:
        p = {"inicio": inicio, "fin": fin, "almacen_id": almacen_id}
        ventas = _uno(db, f"""
            SELECT COUNT(*) AS pedidos, COALESCE(SUM(subtotal - descuento), 0) AS ventas_netas,
                   COALESCE(SUM(subtotal - descuento - costo_total), 0) AS utilidad_bruta,
                   COALESCE(ROUND(AVG(total), 2), 0) AS ticket_promedio
            FROM orden_venta ov
            WHERE estado <> 'CANCELADA' AND fecha BETWEEN :inicio AND :fin AND {FILTRO_ALMACEN}""", p)
        compras = _uno(db, """
            SELECT COUNT(*) AS ordenes, COALESCE(SUM(subtotal), 0) AS compras
            FROM orden_compra WHERE estado <> 'CANCELADA' AND fecha BETWEEN :inicio AND :fin
              AND (CAST(:almacen_id AS INTEGER) IS NULL OR almacen_id = :almacen_id)""", p)
        inventario = _uno(db, """
            SELECT COALESCE(SUM(e.cantidad * pr.costo_promedio), 0) AS valor_inventario,
                   COUNT(*) FILTER (WHERE pr.stock_minimo > 0 AND e.cantidad <= pr.stock_minimo) AS bajo_minimo
            FROM existencia e JOIN producto pr ON pr.id = e.producto_id
            WHERE pr.activo AND (CAST(:almacen_id AS INTEGER) IS NULL OR e.almacen_id = :almacen_id)""", p)
        cartera = _uno(db, """
            SELECT (SELECT COALESCE(SUM(saldo), 0) FROM cuenta_por_cobrar WHERE estado = 'PENDIENTE') AS por_cobrar,
                   (SELECT COALESCE(SUM(saldo), 0) FROM cuenta_por_cobrar
                     WHERE estado = 'PENDIENTE' AND vencimiento < CURRENT_DATE) AS por_cobrar_vencido,
                   (SELECT COALESCE(SUM(saldo), 0) FROM cuenta_por_pagar WHERE estado = 'PENDIENTE') AS por_pagar,
                   (SELECT COALESCE(SUM(saldo), 0) FROM cuenta_por_pagar
                     WHERE estado = 'PENDIENTE' AND vencimiento <= CURRENT_DATE + 7) AS por_pagar_7_dias""", {})
        serie = _varios(db, f"""
            SELECT fecha, SUM(subtotal - descuento) AS ventas, SUM(subtotal - descuento - costo_total) AS utilidad
            FROM orden_venta ov WHERE estado <> 'CANCELADA' AND fecha BETWEEN :inicio AND :fin AND {FILTRO_ALMACEN}
            GROUP BY fecha ORDER BY fecha""", p)
        top = _varios(db, f"""
            SELECT pr.sku, pr.nombre, SUM(d.cantidad) AS unidades, SUM(d.importe) AS importe
            FROM detalle_ov d JOIN orden_venta ov ON ov.id = d.orden_id JOIN producto pr ON pr.id = d.producto_id
            WHERE ov.estado <> 'CANCELADA' AND ov.fecha BETWEEN :inicio AND :fin AND {FILTRO_ALMACEN}
            GROUP BY pr.sku, pr.nombre ORDER BY importe DESC LIMIT 5""", p)
        por_sede = _varios(db, """
            SELECT a.sede, COALESCE(SUM(ov.subtotal - ov.descuento), 0) AS ventas
            FROM almacen a LEFT JOIN orden_venta ov ON ov.almacen_id = a.id AND ov.estado <> 'CANCELADA'
                 AND ov.fecha BETWEEN :inicio AND :fin
            WHERE a.activo GROUP BY a.sede ORDER BY ventas DESC""", p)
        netas = Decimal(ventas["ventas_netas"])
        return {
            "periodo": {"inicio": inicio, "fin": fin, "almacen_id": almacen_id},
            "ventas": {**ventas, "margen_bruto": (Decimal(ventas["utilidad_bruta"]) / netas * 100).quantize(
                Decimal("0.1")) if netas else Decimal("0")},
            "compras": compras, "inventario": inventario, "cartera": cartera,
            "serie_ventas": serie, "top_productos": top, "ventas_por_sede": por_sede,
        }


indicadores = IndicadorService()
