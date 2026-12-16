"""Reportes iniciales (sección 9.5). Cada reporte es solo una definición.

Compras por proveedor; existencias y rotación; ventas por periodo, cliente o vendedor;
reportes financieros; asistencia y vacaciones.
"""
from __future__ import annotations

from app.shared.reporting import Columna as C
from app.shared.reporting import DefinicionReporte, Parametro, hoy, primer_dia_mes, reportes

INI = Parametro("fecha_inicio", "fecha", "Desde", primer_dia_mes, obligatorio=True)
FIN = Parametro("fecha_fin", "fecha", "Hasta", hoy, obligatorio=True)
ALMACEN = Parametro("almacen_id", "entero", "Almacén (opcional)")

DEFINICIONES = [
    DefinicionReporte(
        "compras_por_proveedor", "Compras por proveedor", "Compras",
        "Órdenes de compra no canceladas del periodo, agrupadas por proveedor.",
        """
        SELECT p.razon_social AS proveedor, p.rfc AS rfc, COUNT(oc.id) AS ordenes,
               SUM(oc.subtotal) AS subtotal, SUM(oc.impuestos) AS impuestos, SUM(oc.total) AS total
        FROM orden_compra oc JOIN proveedor p ON p.id = oc.proveedor_id
        WHERE oc.estado <> 'CANCELADA' AND oc.fecha BETWEEN :fecha_inicio AND :fecha_fin
        GROUP BY p.razon_social, p.rfc
        """,
        [C("proveedor", "Proveedor"), C("rfc", "RFC"), C("ordenes", "Órdenes", "entero"),
         C("subtotal", "Subtotal", "dinero"), C("impuestos", "IVA", "dinero"), C("total", "Total", "dinero")],
        [INI, FIN], ["ordenes", "subtotal", "impuestos", "total"], ("compras.consultar",), "-total"),

    DefinicionReporte(
        "existencias", "Existencias valorizadas", "Inventario",
        "Existencia actual por producto y almacén, con su valor al costo promedio.",
        """
        SELECT pr.sku AS sku, pr.nombre AS producto, pr.categoria AS categoria, a.codigo AS almacen,
               e.cantidad AS cantidad, pr.stock_minimo AS stock_minimo, pr.costo_promedio AS costo_promedio,
               ROUND(e.cantidad * pr.costo_promedio, 2) AS valor,
               CASE WHEN pr.stock_minimo > 0 AND e.cantidad <= pr.stock_minimo THEN 'Sí' ELSE '' END AS bajo_minimo
        FROM existencia e JOIN producto pr ON pr.id = e.producto_id JOIN almacen a ON a.id = e.almacen_id
        WHERE pr.activo AND a.activo AND (CAST(:almacen_id AS INTEGER) IS NULL OR e.almacen_id = :almacen_id)
        """,
        [C("sku", "SKU"), C("producto", "Producto"), C("categoria", "Categoría"), C("almacen", "Almacén"),
         C("cantidad", "Existencia", "cantidad"), C("stock_minimo", "Mínimo", "cantidad"),
         C("costo_promedio", "Costo prom.", "dinero"), C("valor", "Valor", "dinero"), C("bajo_minimo", "Bajo mín.")],
        [ALMACEN], ["cantidad", "valor"], ("inventario.consultar",), "sku"),

    DefinicionReporte(
        "rotacion_inventario", "Rotación de inventario", "Inventario",
        "Salidas por venta del periodo frente a la existencia promedio; días de inventario.",
        """
        WITH mov AS (
            SELECT producto_id,
                   SUM(CASE WHEN tipo = 'SALIDA' AND referencia_tipo = 'OrdenVenta' THEN -cantidad ELSE 0 END) AS salidas,
                   SUM(cantidad) AS neto
            FROM movimiento_inventario
            WHERE fecha::date BETWEEN :fecha_inicio AND :fecha_fin
            GROUP BY producto_id
        ), ex AS (SELECT producto_id, SUM(cantidad) AS actual FROM existencia GROUP BY producto_id)
        SELECT pr.sku AS sku, pr.nombre AS producto, COALESCE(mov.salidas, 0) AS salidas,
               COALESCE(ex.actual, 0) AS existencia,
               ROUND((COALESCE(ex.actual, 0) + COALESCE(ex.actual, 0) - COALESCE(mov.neto, 0)) / 2, 3) AS promedio,
               ROUND(COALESCE(mov.salidas, 0) /
                     NULLIF((COALESCE(ex.actual, 0) + COALESCE(ex.actual, 0) - COALESCE(mov.neto, 0)) / 2, 0), 2)
                   AS rotacion,
               ROUND((CAST(:fecha_fin AS DATE) - CAST(:fecha_inicio AS DATE) + 1) /
                     NULLIF(COALESCE(mov.salidas, 0) /
                     NULLIF((COALESCE(ex.actual, 0) + COALESCE(ex.actual, 0) - COALESCE(mov.neto, 0)) / 2, 0), 0), 1)
                   AS dias_inventario
        FROM producto pr LEFT JOIN mov ON mov.producto_id = pr.id LEFT JOIN ex ON ex.producto_id = pr.id
        WHERE pr.activo
        """,
        [C("sku", "SKU"), C("producto", "Producto"), C("salidas", "Unidades vendidas", "cantidad"),
         C("existencia", "Existencia actual", "cantidad"), C("promedio", "Existencia prom.", "cantidad"),
         C("rotacion", "Rotación", "cantidad"), C("dias_inventario", "Días de inventario", "cantidad")],
        [INI, FIN], ["salidas"], ("inventario.consultar",), "-salidas"),

    DefinicionReporte(
        "ventas_por_periodo", "Ventas por periodo", "Ventas",
        "Pedidos no cancelados agrupados por día, semana o mes, con utilidad bruta.",
        """
        SELECT TO_CHAR(DATE_TRUNC(CAST(:agrupacion AS TEXT), ov.fecha), 'YYYY-MM-DD') AS periodo,
               COUNT(*) AS pedidos, SUM(ov.subtotal - ov.descuento) AS ventas_netas, SUM(ov.impuestos) AS impuestos,
               SUM(ov.total) AS total, SUM(ov.costo_total) AS costo,
               SUM(ov.subtotal - ov.descuento - ov.costo_total) AS utilidad_bruta
        FROM orden_venta ov
        WHERE ov.estado <> 'CANCELADA' AND ov.fecha BETWEEN :fecha_inicio AND :fecha_fin
          AND (CAST(:almacen_id AS INTEGER) IS NULL OR ov.almacen_id = :almacen_id)
        GROUP BY 1
        """,
        [C("periodo", "Periodo"), C("pedidos", "Pedidos", "entero"), C("ventas_netas", "Ventas netas", "dinero"),
         C("impuestos", "IVA", "dinero"), C("total", "Total", "dinero"), C("costo", "Costo", "dinero"),
         C("utilidad_bruta", "Utilidad bruta", "dinero")],
        [INI, FIN, Parametro("agrupacion", "texto", "Agrupar por", "day", opciones=["day", "week", "month"]), ALMACEN],
        ["pedidos", "ventas_netas", "impuestos", "total", "costo", "utilidad_bruta"], ("ventas.consultar",), "periodo"),

    DefinicionReporte(
        "ventas_por_cliente", "Ventas por cliente", "Ventas", "Ventas netas del periodo por cliente.",
        """
        SELECT c.nombre AS cliente, c.rfc AS rfc, COUNT(*) AS pedidos,
               SUM(ov.subtotal - ov.descuento) AS ventas_netas, SUM(ov.total) AS total
        FROM orden_venta ov JOIN cliente c ON c.id = ov.cliente_id
        WHERE ov.estado <> 'CANCELADA' AND ov.fecha BETWEEN :fecha_inicio AND :fecha_fin
        GROUP BY c.nombre, c.rfc
        """,
        [C("cliente", "Cliente"), C("rfc", "RFC"), C("pedidos", "Pedidos", "entero"),
         C("ventas_netas", "Ventas netas", "dinero"), C("total", "Total con IVA", "dinero")],
        [INI, FIN], ["pedidos", "ventas_netas", "total"], ("ventas.consultar",), "-ventas_netas"),

    DefinicionReporte(
        "ventas_por_vendedor", "Ventas por vendedor", "Ventas", "Desempeño de cada vendedor en el periodo.",
        """
        SELECT u.nombre AS vendedor, COUNT(*) AS pedidos, SUM(ov.subtotal - ov.descuento) AS ventas_netas,
               SUM(ov.subtotal - ov.descuento - ov.costo_total) AS utilidad_bruta,
               ROUND(AVG(ov.total), 2) AS ticket_promedio
        FROM orden_venta ov JOIN usuario u ON u.id = ov.vendedor_id
        WHERE ov.estado <> 'CANCELADA' AND ov.fecha BETWEEN :fecha_inicio AND :fecha_fin
        GROUP BY u.nombre
        """,
        [C("vendedor", "Vendedor"), C("pedidos", "Pedidos", "entero"), C("ventas_netas", "Ventas netas", "dinero"),
         C("utilidad_bruta", "Utilidad bruta", "dinero"), C("ticket_promedio", "Ticket promedio", "dinero")],
        [INI, FIN], ["pedidos", "ventas_netas", "utilidad_bruta"], ("ventas.consultar",), "-ventas_netas"),

    DefinicionReporte(
        "productos_mas_vendidos", "Productos más vendidos", "Ventas", "Unidades e importe vendido por producto.",
        """
        SELECT pr.sku AS sku, pr.nombre AS producto, pr.categoria AS categoria, SUM(d.cantidad) AS unidades,
               SUM(d.importe) AS importe, SUM(d.importe - ROUND(d.cantidad * d.costo_unitario, 2)) AS utilidad
        FROM detalle_ov d JOIN orden_venta ov ON ov.id = d.orden_id JOIN producto pr ON pr.id = d.producto_id
        WHERE ov.estado <> 'CANCELADA' AND ov.fecha BETWEEN :fecha_inicio AND :fecha_fin
        GROUP BY pr.sku, pr.nombre, pr.categoria
        """,
        [C("sku", "SKU"), C("producto", "Producto"), C("categoria", "Categoría"),
         C("unidades", "Unidades", "cantidad"), C("importe", "Importe", "dinero"), C("utilidad", "Utilidad", "dinero")],
        [INI, FIN], ["unidades", "importe", "utilidad"], ("ventas.consultar",), "-importe"),

    DefinicionReporte(
        "balanza_comprobacion", "Balanza de comprobación", "Contabilidad",
        "Saldo inicial, cargos, abonos y saldo final por cuenta.",
        """
        SELECT c.codigo AS codigo, c.nombre AS cuenta, c.tipo AS tipo,
               COALESCE(SUM(CASE WHEN p.fecha < :fecha_inicio THEN
                   CASE WHEN c.naturaleza = 'DEUDORA' THEN m.cargo - m.abono ELSE m.abono - m.cargo END END), 0)
                   AS saldo_inicial,
               COALESCE(SUM(CASE WHEN p.fecha BETWEEN :fecha_inicio AND :fecha_fin THEN m.cargo END), 0) AS cargos,
               COALESCE(SUM(CASE WHEN p.fecha BETWEEN :fecha_inicio AND :fecha_fin THEN m.abono END), 0) AS abonos,
               COALESCE(SUM(CASE WHEN p.fecha <= :fecha_fin THEN
                   CASE WHEN c.naturaleza = 'DEUDORA' THEN m.cargo - m.abono ELSE m.abono - m.cargo END END), 0)
                   AS saldo_final
        FROM cuenta_contable c
        LEFT JOIN movimiento_poliza m ON m.cuenta_id = c.id
        LEFT JOIN poliza p ON p.id = m.poliza_id
        WHERE c.activo
        GROUP BY c.codigo, c.nombre, c.tipo
        """,
        [C("codigo", "Cuenta"), C("cuenta", "Nombre"), C("tipo", "Tipo"),
         C("saldo_inicial", "Saldo inicial", "dinero"), C("cargos", "Cargos", "dinero"),
         C("abonos", "Abonos", "dinero"), C("saldo_final", "Saldo final", "dinero")],
        [INI, FIN], ["cargos", "abonos"], ("contabilidad.consultar",), "codigo"),

    DefinicionReporte(
        "estado_resultados", "Estado de resultados", "Contabilidad",
        "Ingresos, costo de ventas, gastos y utilidad del periodo.",
        """
        WITH s AS (
            SELECT c.tipo, SUM(CASE WHEN c.naturaleza = 'DEUDORA' THEN m.cargo - m.abono
                                    ELSE m.abono - m.cargo END) AS importe
            FROM movimiento_poliza m JOIN poliza p ON p.id = m.poliza_id JOIN cuenta_contable c ON c.id = m.cuenta_id
            WHERE p.fecha BETWEEN :fecha_inicio AND :fecha_fin AND c.tipo IN ('INGRESO', 'COSTO', 'GASTO')
            GROUP BY c.tipo
        ), v AS (
            SELECT COALESCE(MAX(importe) FILTER (WHERE tipo = 'INGRESO'), 0) AS ingresos,
                   COALESCE(MAX(importe) FILTER (WHERE tipo = 'COSTO'), 0) AS costo,
                   COALESCE(MAX(importe) FILTER (WHERE tipo = 'GASTO'), 0) AS gastos FROM s
        )
        SELECT 1 AS orden, 'Ingresos' AS concepto, ingresos AS importe FROM v
        UNION ALL SELECT 2, 'Costo de ventas', costo FROM v
        UNION ALL SELECT 3, 'Utilidad bruta', ingresos - costo FROM v
        UNION ALL SELECT 4, 'Gastos de operación', gastos FROM v
        UNION ALL SELECT 5, 'Utilidad (pérdida) del periodo', ingresos - costo - gastos FROM v
        """,
        [C("orden", "#", "entero"), C("concepto", "Concepto"), C("importe", "Importe", "dinero")],
        [INI, FIN], [], ("contabilidad.consultar",), "orden"),

    DefinicionReporte(
        "antiguedad_cxc", "Antigüedad de saldos de clientes", "Contabilidad",
        "Saldos pendientes por cliente según días vencidos.",
        """
        SELECT c.nombre AS cliente,
               SUM(CASE WHEN x.vencimiento >= CURRENT_DATE THEN x.saldo ELSE 0 END) AS corriente,
               SUM(CASE WHEN CURRENT_DATE - x.vencimiento BETWEEN 1 AND 30 THEN x.saldo ELSE 0 END) AS d1_30,
               SUM(CASE WHEN CURRENT_DATE - x.vencimiento BETWEEN 31 AND 60 THEN x.saldo ELSE 0 END) AS d31_60,
               SUM(CASE WHEN CURRENT_DATE - x.vencimiento > 60 THEN x.saldo ELSE 0 END) AS d60_mas,
               SUM(x.saldo) AS total
        FROM cuenta_por_cobrar x JOIN cliente c ON c.id = x.cliente_id
        WHERE x.estado = 'PENDIENTE'
        GROUP BY c.nombre
        """,
        [C("cliente", "Cliente"), C("corriente", "Por vencer", "dinero"), C("d1_30", "1–30 días", "dinero"),
         C("d31_60", "31–60 días", "dinero"), C("d60_mas", "Más de 60", "dinero"), C("total", "Total", "dinero")],
        [], ["corriente", "d1_30", "d31_60", "d60_mas", "total"], ("contabilidad.consultar",), "-total"),

    DefinicionReporte(
        "cuentas_por_pagar", "Cuentas por pagar pendientes", "Contabilidad",
        "Obligaciones con proveedores ordenadas por vencimiento.",
        """
        SELECT p.razon_social AS proveedor, x.concepto AS concepto, x.vencimiento AS vencimiento,
               x.monto AS monto, x.saldo AS saldo, CURRENT_DATE - x.vencimiento AS dias_vencido
        FROM cuenta_por_pagar x JOIN proveedor p ON p.id = x.proveedor_id
        WHERE x.estado = 'PENDIENTE'
        """,
        [C("proveedor", "Proveedor"), C("concepto", "Concepto"), C("vencimiento", "Vence", "fecha"),
         C("monto", "Monto", "dinero"), C("saldo", "Saldo", "dinero"), C("dias_vencido", "Días vencido", "entero")],
        [], ["monto", "saldo"], ("contabilidad.consultar",), "vencimiento"),

    DefinicionReporte(
        "asistencia", "Asistencia del personal", "Recursos humanos",
        "Días asistidos, retardos y horas trabajadas por empleado.",
        """
        SELECT e.numero AS numero, e.nombre AS empleado, e.departamento AS departamento,
               COUNT(a.id) FILTER (WHERE a.hora_entrada IS NOT NULL) AS dias_asistidos,
               COUNT(a.id) FILTER (WHERE a.hora_entrada > CAST(:hora_limite AS TIME)) AS retardos,
               ROUND(COALESCE(SUM(EXTRACT(EPOCH FROM (a.hora_salida - a.hora_entrada)) / 3600), 0)::numeric, 1)
                   AS horas
        FROM empleado e
        LEFT JOIN asistencia a ON a.empleado_id = e.id AND a.fecha BETWEEN :fecha_inicio AND :fecha_fin
        WHERE e.activo
        GROUP BY e.numero, e.nombre, e.departamento
        """,
        [C("numero", "Núm."), C("empleado", "Empleado"), C("departamento", "Departamento"),
         C("dias_asistidos", "Días asistidos", "entero"), C("retardos", "Retardos", "entero"),
         C("horas", "Horas trabajadas", "cantidad")],
        [INI, FIN, Parametro("hora_limite", "texto", "Hora límite de entrada", "09:10")],
        ["dias_asistidos", "retardos", "horas"], ("rrhh.consultar",), "numero"),

    DefinicionReporte(
        "vacaciones", "Vacaciones", "Recursos humanos", "Solicitudes de vacaciones que inician en el periodo.",
        """
        SELECT e.nombre AS empleado, e.departamento AS departamento, s.fecha_inicio AS inicio, s.fecha_fin AS fin,
               s.dias AS dias, s.estado AS estado
        FROM solicitud_vacaciones s JOIN empleado e ON e.id = s.empleado_id
        WHERE s.fecha_inicio BETWEEN :fecha_inicio AND :fecha_fin
        """,
        [C("empleado", "Empleado"), C("departamento", "Departamento"), C("inicio", "Inicio", "fecha"),
         C("fin", "Fin", "fecha"), C("dias", "Días hábiles", "entero"), C("estado", "Estado")],
        [Parametro("fecha_inicio", "fecha", "Desde", lambda: hoy().replace(month=1, day=1), obligatorio=True),
         Parametro("fecha_fin", "fecha", "Hasta", lambda: hoy().replace(month=12, day=31), obligatorio=True)],
        ["dias"], ("rrhh.consultar",), "inicio"),
]


def registrar_definiciones() -> None:
    for d in DEFINICIONES:
        reportes.registrar(d)
